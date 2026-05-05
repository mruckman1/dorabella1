"""Figure 2: dictcollision net_signal under three baselines.

Revised after reviewer flagged baseline-construction problem:

  - Locked-alphabet shuffles (red): take the BASE_MAPPING alphabet,
    apply to shuffled ciphers, score net_signal. THIS IS THE WRONG
    BASELINE: it locks the alphabet that produced the cipher's
    positive score and applies it to shuffles, destroying the
    alphabet-search degree of freedom.
  - Matched-budget SA shuffles (orange): for each shuffled cipher,
    run full SA pipeline (3000 random restarts, 8000 iters each),
    take best-of-SA alphabet, score net_signal. THIS IS THE PROPER
    BASELINE.
  - Real Italian text 87-char windows (green): for reference.

Plus three reference markers:
  - Cipher under BASE_MAPPING (locked alphabet): +0.556 (the candidate
    alphabet's score)
  - Cipher under matched-budget SA: +0.150 (the SA-quadgram-optimum,
    degenerate)

The figure now honestly shows the asymmetry: BASE_MAPPING beats
locked-alphabet shuffles dramatically, but the cipher's own SA at
matched depth FAILS to find BASE_MAPPING and produces less Italian
content than typical matched-budget shuffles.

Output: paper/figures/fig2_netsignal_distribution.pdf
"""
from __future__ import annotations

import csv
import math
import random
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parent.parent.parent
DATA = REPO / "data"
CACHE = DATA / "_corpus_cache"
OUT = REPO / "paper" / "figures" / "fig2_netsignal_distribution.pdf"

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

BASE_MAPPING = {
    1: 'd', 2: 'u', 3: 's', 5: 'n', 6: 'r', 7: 'i', 9: 'l',
    10: 'c', 11: 't', 13: 'a', 14: 'o', 16: 'o', 17: 'm',
    21: 'e', 22: 'q', 20: 'v', 15: 'p',
    0: 'c', 8: 'a', 18: 'v',
}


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


def score_text(text, vocab, min_word=4):
    _, path = best_segmentation_dp(text, vocab, min_word=min_word)
    words = [w for _, _, w, _ in path]
    if len(words) < 5:
        return None
    try:
        return dictcollision.classify(words, vocab).net_signal
    except Exception:
        return None


def main():
    print("Generating Figure 2: dictcollision net_signal under three baselines")

    italian_words = {w for w in re.findall(r"[a-z]+", normalize_italian(
        (CACHE / "manzoni_promessi_sposi.txt").read_text(errors="ignore")
        + " " + (CACHE / "dante_divina_commedia.txt").read_text(errors="ignore")
        + " " + normalize_italian((CACHE / "cosi_libretto.txt").read_text(errors="ignore"))))
        if 4 <= len(w) <= 15}
    print(f"  Italian dict (4-15): {len(italian_words):,}")

    # ===== Baseline A: locked-alphabet shuffles (the WRONG baseline) =====
    print("  Computing locked-alphabet shuffle baseline (n=500)...")
    plain = "".join(BASE_MAPPING[idx] for idx in CT_IDXS)
    cipher_locked_ns = score_text(plain, italian_words)
    rng = random.Random(40000)
    locked_shuffle_ns = []
    for _ in range(500):
        shuffled = list(CT_IDXS)
        rng.shuffle(shuffled)
        sh_plain = "".join(BASE_MAPPING[idx] for idx in shuffled)
        ns = score_text(sh_plain, italian_words)
        if ns is not None:
            locked_shuffle_ns.append(ns)
    print(f"  Locked-alphabet shuffles: mean={np.mean(locked_shuffle_ns):+.3f}, "
          f"std={np.std(locked_shuffle_ns):.3f}")

    # ===== Baseline B: matched-budget SA shuffles =====
    # Loaded from move78 CSV
    move78_csv = DATA / "move78_matched_budget_baseline.csv"
    matched_shuffle_ns = []
    cipher_matched_ns = None
    with move78_csv.open() as f:
        reader = csv.reader(f)
        header = next(reader)
        for row in reader:
            if not row or len(row) < 3:
                break  # blank line ends the shuffle data
            if row[0] == "actual_cipher":
                cipher_matched_ns = float(row[2])
                continue
            try:
                idx = int(row[0])  # only integer-indexed rows are shuffles
                sh_ns = float(row[2])
                matched_shuffle_ns.append(sh_ns)
            except (ValueError, IndexError):
                break  # non-shuffle row encountered, stop
    print(f"  Matched-budget shuffles: mean={np.mean(matched_shuffle_ns):+.3f}, "
          f"std={np.std(matched_shuffle_ns):.3f}, n={len(matched_shuffle_ns)}")

    # ===== Reference C: real Italian text =====
    print("  Computing real-Italian baseline (n=200, 87-char windows)...")
    real_text = re.sub(r"[^a-z]", "", normalize_italian(
        (CACHE / "manzoni_promessi_sposi.txt").read_text(errors="ignore")))
    rng2 = random.Random(50000)
    real_ns = []
    for _ in range(200):
        start = rng2.randrange(len(real_text) - 100)
        window = real_text[start:start + 87]
        ns = score_text(window, italian_words)
        if ns is not None:
            real_ns.append(ns)
    print(f"  Real Italian: mean={np.mean(real_ns):+.3f}, std={np.std(real_ns):.3f}")

    # ===== Plot =====
    fig, ax = plt.subplots(figsize=(8, 4.5))

    # Histograms
    ax.hist(locked_shuffle_ns, bins=25, alpha=0.5, color='#e57373',
            edgecolor='#b71c1c',
            label=f'Locked-alphabet shuffles (improper baseline)\n'
                   f'n={len(locked_shuffle_ns)}, mean={np.mean(locked_shuffle_ns):+.3f}')
    ax.hist(matched_shuffle_ns, bins=15, alpha=0.7, color='#ff9800',
            edgecolor='#e65100',
            label=f'Matched-budget SA shuffles (proper baseline)\n'
                   f'n={len(matched_shuffle_ns)}, mean={np.mean(matched_shuffle_ns):+.3f}')
    ax.hist(real_ns, bins=25, alpha=0.45, color='#81c784',
            edgecolor='#1b5e20',
            label=f'Real Italian 87-char windows\n'
                   f'n={len(real_ns)}, mean={np.mean(real_ns):+.3f}')

    # Markers
    z_locked = (cipher_locked_ns - np.mean(locked_shuffle_ns)) / np.std(locked_shuffle_ns)
    z_matched = (cipher_matched_ns - np.mean(matched_shuffle_ns)) / np.std(matched_shuffle_ns)

    ax.axvline(cipher_locked_ns, color='#1565c0', linewidth=2.5,
               label=f'Cipher under BASE_MAPPING (locked)\n'
                      f'+{cipher_locked_ns:.3f} (improper z={z_locked:+.2f})')
    ax.axvline(cipher_matched_ns, color='#7b1fa2', linewidth=2.5, linestyle='--',
               label=f'Cipher under matched-budget SA\n'
                      f'+{cipher_matched_ns:.3f} (proper z={z_matched:+.2f})')

    ax.set_xlabel('dictcollision net_signal', fontsize=10)
    ax.set_ylabel('Count', fontsize=10)
    ax.set_title("Cipher vs. shuffle baselines under two baseline constructions",
                  fontsize=10)
    ax.legend(loc='upper left', fontsize=7.5, framealpha=0.9)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUT, format='pdf', bbox_inches='tight')
    print(f"  Wrote {OUT}")


if __name__ == "__main__":
    main()
