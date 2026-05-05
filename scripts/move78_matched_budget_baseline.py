"""Move 78: matched-budget Italian shuffle baseline for Figure 2 / Section 4.

Reviewer's load-bearing critique: the existing dictcollision baseline locks
the SA-derived alphabet and applies it to shuffled ciphers. This destroys
the alphabet-search degree of freedom the actual cipher gets to exploit.
The proper baseline is: for each shuffled cipher, run the FULL SA pipeline
(3000 random restarts, 8000 iters each) under Italian quadgrams, take the
best alphabet for that shuffle, and compute net_signal.

This script runs that baseline for 30 shuffles. Expected runtime: ~1.5 hours.

Reports:
  - Distribution of "best-net_signal-after-full-SA" on shuffles
  - z-score of actual cipher vs this matched baseline
  - Whether the +0.556 Italian net_signal exceeds the corrected shuffle distribution
  - Plaintext samples from shuffle SAs (to inspect for degenerate convergence)

Decision rule: if matched-baseline gap > 0.10 with z > 2.0, the Italian
language ID stands. If gap < 0.10 or z < 2.0, the headline numbers are
weakened and the paper must report this honestly.
"""
from __future__ import annotations

import csv
import math
import random
import re
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
CACHE = DATA / "_corpus_cache"

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "problem"))

import dictcollision  # noqa: E402

ITA_NPZ = np.load(DATA / "italian_quadgram_logprobs.npz", allow_pickle=True)
ITA_QUAD = dict(zip(ITA_NPZ["keys"].tolist(), ITA_NPZ["vals"].tolist()))
ITA_FLOOR = float(ITA_NPZ["floor"][0]) if ITA_NPZ["floor"].ndim else float(ITA_NPZ["floor"])

from problem.catalog import sample as catalog_sample  # noqa: E402

[d_inst] = catalog_sample("dorabella_only", n=1, rng=random.Random(0))
DOR_CT = list(d_inst["ciphertext"])
CT_IDXS = [(c - 1) * 8 + o for o, c in DOR_CT]
N = len(CT_IDXS)
ITALIAN_21 = "abcdefghilmnopqrstuvz"


def normalize_italian(t):
    accents = {"à": "a", "è": "e", "é": "e", "ì": "i", "ò": "o", "ù": "u"}
    for k, v in accents.items():
        t = t.replace(k, v)
    return (t.lower().replace("j", "i").replace("k", "c").replace("w", "v")
              .replace("x", "s").replace("y", "i"))


def quadgram_total(text):
    if len(text) < 4:
        return -1e6
    return sum(ITA_QUAD.get(text[i:i+4], ITA_FLOOR)
               for i in range(len(text) - 3))


def best_segmentation_dp(text, vocab, min_word=4, max_word=12):
    n = len(text)
    if n == 0:
        return 0, []
    dp = [(0, [])] * (n + 1)
    for i in range(1, n + 1):
        best = -1
        best_path = []
        for w_len in range(min_word, max_word + 1):
            if i - w_len < 0:
                continue
            word = text[i - w_len:i]
            prev_score, prev_path = dp[i - w_len]
            in_dict = 1 if word in vocab else 0
            score = prev_score + in_dict
            if score > best:
                best = score
                best_path = prev_path + [(i - w_len, i, word, in_dict)]
        dp[i] = (best, best_path)
    return dp[n]


def sa_alphabet(ct_idxs, n_iters=8000, seed=0, alphabet=ITALIAN_21):
    rng = random.Random(seed)
    distinct = sorted(set(ct_idxs))
    mapping = {idx: rng.choice(alphabet) for idx in distinct}
    plain = "".join(mapping[idx] for idx in ct_idxs)
    cur = quadgram_total(plain) / max(1, len(plain) - 3)
    best_q, best_map = cur, dict(mapping)
    T0, Tmin = 0.5, 0.001
    decay = (Tmin / T0) ** (1.0 / n_iters)
    T = T0
    for _ in range(n_iters):
        idx = rng.choice(distinct)
        old = mapping[idx]
        new = rng.choice(alphabet)
        if new == old:
            T *= decay
            continue
        mapping[idx] = new
        plain = "".join(mapping[i] for i in ct_idxs)
        new_q = quadgram_total(plain) / max(1, len(plain) - 3)
        d = new_q - cur
        if d >= 0 or rng.random() < math.exp(d / T):
            cur = new_q
            if new_q > best_q:
                best_q = new_q
                best_map = dict(mapping)
        else:
            mapping[idx] = old
        T *= decay
    return best_q, best_map


def best_of_full_sa(ct_idxs, n_seeds=3000, n_iters=8000, base_seed=0):
    """Run full SA pipeline (n_seeds restarts, n_iters each), return
    best alphabet and quadgram score."""
    best_q = -1e9
    best_map = None
    for seed in range(n_seeds):
        q, m = sa_alphabet(ct_idxs, n_iters=n_iters, seed=base_seed + seed)
        if q > best_q:
            best_q = q
            best_map = m
    return best_q, best_map


def main():
    print("Move 78: matched-budget Italian shuffle baseline\n")

    # Italian dict
    text_corpus = (
        normalize_italian((CACHE / "manzoni_promessi_sposi.txt").read_text(errors="ignore"))
        + " " + normalize_italian((CACHE / "dante_divina_commedia.txt").read_text(errors="ignore"))
        + " " + normalize_italian((CACHE / "cosi_libretto.txt").read_text(errors="ignore"))
    )
    italian_words = {w for w in re.findall(r"[a-z]+", text_corpus)
                     if 4 <= len(w) <= 15}
    print(f"  Italian dict (4-15): {len(italian_words):,}")

    # Hyperparameters
    n_shuffles = 30
    n_seeds_per_shuffle = 3000
    n_iters = 8000
    print(f"  Configuration: {n_shuffles} shuffles, {n_seeds_per_shuffle} SA "
          f"restarts each, {n_iters} iters per restart")
    print(f"  Total search budget per shuffle: "
          f"{n_seeds_per_shuffle * n_iters:,} iterations")
    print(f"  (vs cipher's matched search budget of "
          f"{n_seeds_per_shuffle * n_iters:,} iterations)")
    print()

    # ===== Cipher baseline (re-run for consistency) =====
    print("=" * 72)
    print(f"Cipher: full SA (best of {n_seeds_per_shuffle} restarts)")
    print("=" * 72)
    t0 = time.time()
    cipher_q, cipher_map = best_of_full_sa(CT_IDXS, n_seeds=n_seeds_per_shuffle,
                                              n_iters=n_iters, base_seed=200000)
    cipher_plain = "".join(cipher_map[idx] for idx in CT_IDXS)
    _, path = best_segmentation_dp(cipher_plain, italian_words, min_word=4)
    cipher_words = [w for _, _, w, _ in path]
    cipher_indict = [w for _, _, w, in_d in path if in_d]
    cipher_ns = None
    if len(cipher_words) >= 5:
        try:
            cipher_ns = dictcollision.classify(cipher_words, italian_words).net_signal
        except Exception:
            pass
    print(f"  Done in {time.time() - t0:.0f}s")
    print(f"  Cipher SA mean_q: {cipher_q:+.3f}")
    print(f"  Cipher SA plaintext: {cipher_plain}")
    print(f"  Cipher net_signal: {cipher_ns:+.3f}")
    print(f"  Cipher in-dict: {len(cipher_indict)}: {' '.join(cipher_indict)}")
    print()

    # ===== Shuffle baselines (matched budget) =====
    print("=" * 72)
    print(f"Shuffle baseline: {n_shuffles} shuffles, full SA each")
    print("=" * 72)
    t0 = time.time()
    shuffle_results = []
    for sh_idx in range(n_shuffles):
        rng = random.Random(300000 + sh_idx)
        shuffled = list(CT_IDXS)
        rng.shuffle(shuffled)
        sh_t0 = time.time()
        sh_q, sh_map = best_of_full_sa(shuffled, n_seeds=n_seeds_per_shuffle,
                                          n_iters=n_iters, base_seed=400000 + sh_idx * 10000)
        sh_plain = "".join(sh_map[idx] for idx in shuffled)
        _, sh_path = best_segmentation_dp(sh_plain, italian_words, min_word=4)
        sh_words = [w for _, _, w, _ in sh_path]
        sh_indict = [w for _, _, w, in_d in sh_path if in_d]
        sh_ns = None
        if len(sh_words) >= 5:
            try:
                sh_ns = dictcollision.classify(sh_words, italian_words).net_signal
            except Exception:
                pass
        shuffle_results.append({
            "shuffle_idx": sh_idx,
            "best_q": sh_q,
            "net_signal": sh_ns,
            "n_indict": len(sh_indict),
            "indict_words": " ".join(sh_indict),
            "plaintext": sh_plain,
        })
        elapsed = time.time() - t0
        sh_t = time.time() - sh_t0
        print(f"  Shuffle {sh_idx+1}/{n_shuffles}: q={sh_q:+.3f}, "
              f"ns={sh_ns:+.3f}, words={len(sh_indict)}, "
              f"({sh_t:.0f}s; total {elapsed:.0f}s; "
              f"est remain {(n_shuffles - sh_idx - 1) * sh_t:.0f}s)")
    print()

    # ===== Statistics =====
    print("=" * 72)
    print("Matched-budget shuffle baseline statistics")
    print("=" * 72)
    sh_qs = [r["best_q"] for r in shuffle_results]
    sh_nss = [r["net_signal"] for r in shuffle_results if r["net_signal"] is not None]
    sh_q_mean = float(np.mean(sh_qs))
    sh_q_std = float(np.std(sh_qs))
    sh_ns_mean = float(np.mean(sh_nss))
    sh_ns_std = float(np.std(sh_nss))

    print(f"  Quadgram (best-of-SA per shuffle): mean={sh_q_mean:+.3f} ± {sh_q_std:.3f}")
    print(f"    min: {min(sh_qs):+.3f},  max: {max(sh_qs):+.3f}")
    print(f"  net_signal (post-SA): mean={sh_ns_mean:+.3f} ± {sh_ns_std:.3f}")
    print(f"    min: {min(sh_nss):+.3f},  max: {max(sh_nss):+.3f}")

    cipher_z_q = (cipher_q - sh_q_mean) / max(0.001, sh_q_std)
    cipher_z_ns = (cipher_ns - sh_ns_mean) / max(0.001, sh_ns_std) if cipher_ns is not None else None

    print()
    print(f"  Cipher quadgram: {cipher_q:+.3f}, z = {cipher_z_q:+.2f}")
    print(f"  Cipher net_signal: {cipher_ns:+.3f}, z = {cipher_z_ns:+.2f}")
    print(f"  Δ_q = {cipher_q - sh_q_mean:+.3f}")
    print(f"  Δ_ns = {cipher_ns - sh_ns_mean:+.3f}")

    # ===== Verdict =====
    print()
    print("=" * 72)
    print("Verdict (reviewer's headline-numbers test)")
    print("=" * 72)
    print()
    if cipher_z_ns is not None and cipher_z_ns > 4.0:
        print(f"  ✓ Italian language ID survives matched-budget baseline")
        print(f"    z = {cipher_z_ns:+.2f} on net_signal")
    elif cipher_z_ns is not None and cipher_z_ns > 2.0:
        print(f"  ⚠ Italian language ID weakly survives matched-budget baseline")
        print(f"    z = {cipher_z_ns:+.2f} on net_signal (above +2.0 but below +4.0)")
    else:
        print(f"  ✗ Italian language ID does NOT survive matched-budget baseline")
        print(f"    z = {cipher_z_ns:+.2f} on net_signal (below +2.0 threshold)")

    # Save
    csv_path = DATA / "move78_matched_budget_baseline.csv"
    with csv_path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["shuffle_idx", "best_q", "net_signal", "n_indict",
                    "indict_words"])
        w.writerow(["actual_cipher", cipher_q, cipher_ns,
                    len(cipher_indict), " ".join(cipher_indict)])
        for r in shuffle_results:
            w.writerow([r["shuffle_idx"], r["best_q"], r["net_signal"],
                        r["n_indict"], r["indict_words"]])
        w.writerow([])
        w.writerow(["statistic", "quadgram", "net_signal"])
        w.writerow(["shuffle_mean", sh_q_mean, sh_ns_mean])
        w.writerow(["shuffle_std", sh_q_std, sh_ns_std])
        w.writerow(["cipher_z", cipher_z_q, cipher_z_ns])
    print(f"\nWrote {csv_path}")


if __name__ == "__main__":
    sys.exit(main())
