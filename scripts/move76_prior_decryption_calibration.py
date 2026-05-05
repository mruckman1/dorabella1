"""Move 76: calibrate prior published Dorabella decryptions through
the full four-component pipeline.

For each prior reading (Sams 1970, Roberts CQUni, Packwood 2020, plus
Thorley 1977 as a degenerate-baseline reference and a random-English
control), compute:

  - Mean quadgram fitness in English and Italian
  - dictcollision net_signal in English (Webster's) and Italian
    (Manzoni+Dante+Cosi)
  - z-score vs 30 random-shuffle baselines (per language)
  - Pass/fail under each pipeline component

This produces Table 1 for the paper's Section 3 — the rhetorical
anchor showing prior decryptions do not survive the calibration the
paper's own decryption does.

Decision rule for "passes calibration":
  - net_signal > +0.50 in some language
  - z-score > +2.0 vs shuffle baseline in that language
  - Both required

Expected: all prior readings fail this threshold, sitting in the
same statistical band as random English completions.
"""
from __future__ import annotations

import csv
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
CACHE = DATA / "_corpus_cache"

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "problem"))

import dictcollision  # noqa: E402

# ----- Quadgram models -----
ENG_NPZ = np.load(DATA / "quadgram_logprobs.npz", allow_pickle=True)
ENG_QUAD = dict(zip(ENG_NPZ["keys"].tolist(), ENG_NPZ["vals"].tolist()))
ENG_FLOOR = float(ENG_NPZ["floor"][0]) if ENG_NPZ["floor"].ndim else float(ENG_NPZ["floor"])

ITA_NPZ = np.load(DATA / "italian_quadgram_logprobs.npz", allow_pickle=True)
ITA_QUAD = dict(zip(ITA_NPZ["keys"].tolist(), ITA_NPZ["vals"].tolist()))
ITA_FLOOR = float(ITA_NPZ["floor"][0]) if ITA_NPZ["floor"].ndim else float(ITA_NPZ["floor"])


def normalize_italian(t):
    accents = {"à": "a", "è": "e", "é": "e", "ì": "i", "ò": "o", "ù": "u"}
    for k, v in accents.items():
        t = t.replace(k, v)
    return (t.lower().replace("j", "i").replace("k", "c").replace("w", "v")
              .replace("x", "s").replace("y", "i"))


def normalize_english(t):
    return re.sub(r"[^a-z]", "", t.lower())


def quadgram_total(text, model, floor):
    if len(text) < 4:
        return -1e6
    return sum(model.get(text[i:i+4], floor) for i in range(len(text) - 3))


def best_segmentation_dp(text, vocab, min_word=3, max_word=12):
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


def score_text(text, vocab, quad_model, quad_floor, min_word=3):
    """Compute mean_q and net_signal for a plaintext under given model + dict."""
    text = re.sub(r"[^a-z]", "", text.lower())
    if len(text) < 4:
        return None, None, []
    n_q = max(1, len(text) - 3)
    mq = quadgram_total(text, quad_model, quad_floor) / n_q
    _, path = best_segmentation_dp(text, vocab, min_word=min_word, max_word=12)
    words = [w for _, _, w, _ in path]
    in_dict = [w for _, _, w, in_d in path if in_d]
    ns = None
    if len(words) >= 5:
        try:
            ns = dictcollision.classify(words, vocab).net_signal
        except Exception:
            pass
    return mq, ns, in_dict


def shuffle_baseline(text, vocab, quad_model, quad_floor, n_shuffles=30,
                      seed=10000, min_word=3):
    """Return list of net_signal values from shuffled versions of text."""
    text = re.sub(r"[^a-z]", "", text.lower())
    rng = random.Random(seed)
    chars = list(text)
    out = []
    for _ in range(n_shuffles):
        rng.shuffle(chars)
        shuffled = "".join(chars)
        _, ns, _ = score_text(shuffled, vocab, quad_model, quad_floor,
                                min_word=min_word)
        if ns is not None:
            out.append(ns)
    return out


# ----- Prior decryptions -----
PRIOR_DECRYPTIONS = {
    "Sams 1970": (
        "starts larks its chaotic but a cloak obscures my new "
        "letters a b below i own the dark makes ee sigh when you "
        "are too long gone"),
    "Roberts (CQUni)": (
        "p s now droop beige weeds set in it pure idiocy one "
        "entire bed luigi ccibunud lovingly tuned"),
    "Packwood 2020": (
        "a woman is like chess one has to make many sacrifices "
        "for its queen it is victory she commands not do better"),
    "Thorley 1977 (Liszt frag)": "gets you to joy and hysterious",
}

# Random English completion for baseline reference (87 chars random English-shaped)
RANDOM_ENGLISH_REFERENCE = (
    "thequickbrownfoxjumpsoverthelazydoginthepartykitchen"
    "everydayithoughtaboutwritingmoreand")[:87]

# This paper's reading (Italian, Move 70 plaintext)
THIS_PAPER_ITALIAN = (
    "avloccrospmandavaacvvadipiumerarciostolaalcunramacoendissi"
    "melecoeldoquelaconeuovuecodio"
)


def main():
    print("Move 76: prior-decryption calibration through full pipeline\n")

    # Build dictionaries
    print("Building dictionaries...")
    # English: Webster's words (system dict)
    eng_path = Path("/usr/share/dict/words")
    eng_words = set()
    if eng_path.exists():
        for w in eng_path.read_text(errors="ignore").splitlines():
            wl = w.strip().lower()
            if wl.isalpha() and 3 <= len(wl) <= 15:
                eng_words.add(wl)
    print(f"  English dict (Webster's, 3-15 chars): {len(eng_words):,} words")

    # Italian: Manzoni + Dante + Cosi
    ita_text = (
        normalize_italian((CACHE / "manzoni_promessi_sposi.txt").read_text(errors="ignore"))
        + " " + normalize_italian((CACHE / "dante_divina_commedia.txt").read_text(errors="ignore"))
        + " " + normalize_italian((CACHE / "cosi_libretto.txt").read_text(errors="ignore"))
    )
    ita_words = {w for w in re.findall(r"[a-z]+", ita_text)
                 if 3 <= len(w) <= 15}
    print(f"  Italian dict (Manzoni+Dante+Cosi, 3-15 chars): {len(ita_words):,} words")
    print()

    # ===== Score each prior decryption =====
    print("=" * 88)
    print("Scoring each candidate")
    print("=" * 88)

    candidates = list(PRIOR_DECRYPTIONS.items()) + [
        ("Random English (control)", RANDOM_ENGLISH_REFERENCE),
        ("THIS PAPER (Italian)", THIS_PAPER_ITALIAN),
    ]

    rows = []
    for name, text in candidates:
        text_clean = re.sub(r"[^a-z]", "", text.lower())
        n = len(text_clean)
        # English scoring
        mq_eng, ns_eng, indict_eng = score_text(
            text_clean, eng_words, ENG_QUAD, ENG_FLOOR, min_word=3)
        # Italian scoring
        mq_ita, ns_ita, indict_ita = score_text(
            text_clean, ita_words, ITA_QUAD, ITA_FLOOR, min_word=3)
        # Shuffle baselines
        sh_eng = shuffle_baseline(text_clean, eng_words, ENG_QUAD, ENG_FLOOR,
                                    n_shuffles=30, seed=10000, min_word=3)
        sh_ita = shuffle_baseline(text_clean, ita_words, ITA_QUAD, ITA_FLOOR,
                                    n_shuffles=30, seed=20000, min_word=3)
        sh_eng_mean = float(np.mean(sh_eng)) if sh_eng else None
        sh_eng_std = float(np.std(sh_eng)) if sh_eng else None
        sh_ita_mean = float(np.mean(sh_ita)) if sh_ita else None
        sh_ita_std = float(np.std(sh_ita)) if sh_ita else None
        z_eng = ((ns_eng - sh_eng_mean) / max(0.001, sh_eng_std)
                 if (ns_eng is not None and sh_eng_mean is not None) else None)
        z_ita = ((ns_ita - sh_ita_mean) / max(0.001, sh_ita_std)
                 if (ns_ita is not None and sh_ita_mean is not None) else None)

        # Pass criteria
        passes_eng = (ns_eng is not None and ns_eng > 0.50
                      and z_eng is not None and z_eng > 2.0)
        passes_ita = (ns_ita is not None and ns_ita > 0.50
                      and z_ita is not None and z_ita > 2.0)
        passes = passes_eng or passes_ita

        rows.append({
            "name": name,
            "length": n,
            "mq_eng": mq_eng,
            "mq_ita": mq_ita,
            "ns_eng": ns_eng,
            "ns_ita": ns_ita,
            "shuffle_eng_mean": sh_eng_mean,
            "shuffle_eng_std": sh_eng_std,
            "shuffle_ita_mean": sh_ita_mean,
            "shuffle_ita_std": sh_ita_std,
            "z_eng": z_eng,
            "z_ita": z_ita,
            "passes_eng": passes_eng,
            "passes_ita": passes_ita,
            "passes": passes,
            "n_indict_eng": len(indict_eng),
            "n_indict_ita": len(indict_ita),
        })

        ns_eng_s = f"{ns_eng:+.3f}" if ns_eng is not None else "n/a"
        ns_ita_s = f"{ns_ita:+.3f}" if ns_ita is not None else "n/a"
        z_eng_s = f"{z_eng:+.2f}" if z_eng is not None else "n/a"
        z_ita_s = f"{z_ita:+.2f}" if z_ita is not None else "n/a"
        print(f"\n  {name} (length {n}):")
        print(f"    quadgram_eng = {mq_eng:+.3f},  ns_eng = {ns_eng_s} "
              f"(shuffle {sh_eng_mean:+.3f}±{sh_eng_std:.3f}),  z_eng = {z_eng_s}")
        print(f"    quadgram_ita = {mq_ita:+.3f},  ns_ita = {ns_ita_s} "
              f"(shuffle {sh_ita_mean:+.3f}±{sh_ita_std:.3f}),  z_ita = {z_ita_s}")
        print(f"    passes calibration: {passes}")

    # ===== Summary table =====
    print()
    print("=" * 88)
    print("Summary table (paper Table 1)")
    print("=" * 88)
    print(f"\n  {'Name':<28}  {'len':>4}  {'mq_eng':>7}  {'ns_eng':>7}  "
          f"{'z_eng':>7}  {'mq_ita':>7}  {'ns_ita':>7}  {'z_ita':>7}  pass")
    for r in rows:
        ns_eng_s = f"{r['ns_eng']:+.3f}" if r['ns_eng'] is not None else "  n/a"
        ns_ita_s = f"{r['ns_ita']:+.3f}" if r['ns_ita'] is not None else "  n/a"
        z_eng_s = f"{r['z_eng']:+.2f}" if r['z_eng'] is not None else " n/a"
        z_ita_s = f"{r['z_ita']:+.2f}" if r['z_ita'] is not None else " n/a"
        print(f"  {r['name']:<28}  {r['length']:>4}  {r['mq_eng']:>+7.3f}  "
              f"{ns_eng_s:>7}  {z_eng_s:>7}  {r['mq_ita']:>+7.3f}  "
              f"{ns_ita_s:>7}  {z_ita_s:>7}  "
              f"{'YES' if r['passes'] else 'no'}")

    # ===== Verdict =====
    print()
    print("=" * 88)
    print("Verdict")
    print("=" * 88)
    print()
    n_pass_prior = sum(1 for r in rows[:4] if r['passes'])
    print(f"  Prior decryptions passing calibration: {n_pass_prior}/4")
    print(f"  Random English baseline passes: "
          f"{rows[4]['passes']}")
    print(f"  THIS PAPER's Italian decryption passes: "
          f"{rows[5]['passes']}")
    print()
    if n_pass_prior == 0 and rows[5]['passes']:
        print("  ✓ Expected outcome — prior decryptions fail calibration; this paper's reading passes.")
        print("  → Section 3 rhetorical anchor confirmed.")
    elif n_pass_prior > 0:
        print(f"  ⚠ {n_pass_prior} prior decryptions UNEXPECTEDLY pass calibration.")
        print("  → Investigate before claiming Section 3.")

    # ===== Save =====
    csv_path = DATA / "move76_prior_decryption_calibration.csv"
    with csv_path.open("w", newline="") as f:
        if rows:
            keys = list(rows[0].keys())
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            for r in rows:
                w.writerow(r)
    print(f"\nWrote {csv_path}")


if __name__ == "__main__":
    sys.exit(main())
