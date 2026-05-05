"""Move 76b: substitution-consistency test for prior published
Dorabella decryptions.

Move 76 found that Sams 1970 and Packwood 2020 PASS plaintext-level
dictcollision calibration (their English text scores like English
text — naturally, since they wrote English). This is not the right
calibration for "is this a valid decryption of the cipher?"

The right test is: does the candidate's plaintext, when aligned with
the cipher symbols, derive a self-consistent bijective substitution?

For each prior reading:
  1. Length-check: prior must have exactly 87 characters (the cipher's
     symbol count, ignoring the dot punctuation). If not, the reading
     cannot be a substitution decryption at all.
  2. Bijection-check: each cipher symbol must map to exactly one letter
     across all its occurrences. Count conflicts.
  3. Coverage-check: how many of the 24 cipher symbols are mapped by
     the reading?
  4. Reverse-check: each letter should map back to a small set of
     cipher symbols (homophonic) or one (bijective). If letter→symbol
     mapping is many-to-many, the reading isn't a substitution.

Compare prior readings to THIS PAPER's reading (which has 0 conflicts
among confirmed indices, with 3 indices residual/homophonic).
"""
from __future__ import annotations

import csv
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "problem"))

from problem.catalog import sample as catalog_sample  # noqa: E402

# Load cipher
[d_inst] = catalog_sample("dorabella_only", n=1, rng=random.Random(0))
DOR_CT = list(d_inst["ciphertext"])
CT_IDXS = [(c - 1) * 8 + o for o, c in DOR_CT]
N = len(CT_IDXS)


# ----- Prior decryptions (verbatim from each author) -----
# Sams 1970: published in *Musical Times*, March 1970
# Roberts (CQUni): online materials, ~2010s
# Packwood 2020: Packwood Tower, 2020
# Thorley 1977: Liszt fragment claim, included for completeness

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
    "Thorley 1977 (Liszt)": "gets you to joy and hysterious",
}

# THIS PAPER's reading (87 chars, Italian)
THIS_PAPER = (
    "avloccrospmandavaacvvadipiumerarciostolaalcunramacoendissi"
    "melecoeldoquelaconeuovuecodio"
)


def normalize(text):
    """Strip non-letter chars, lowercase."""
    return re.sub(r"[^a-z]", "", text.lower())


def align_substitution(plaintext, cipher_idxs):
    """Try to align plaintext with cipher symbols position-by-position.
    Return (n_conflicts, idx_to_letters_map, length_match).

    n_conflicts = number of cipher indices that map to >1 letter
    idx_to_letters_map = dict {cipher_idx: set(letters)}
    length_match = (len(plaintext) == len(cipher_idxs))
    """
    pt = normalize(plaintext)
    n_ct = len(cipher_idxs)
    length_match = (len(pt) == n_ct)

    # Even if length doesn't match, attempt position-by-position alignment
    # over the overlapping prefix
    aligned_len = min(len(pt), n_ct)
    idx_letters = defaultdict(set)
    for i in range(aligned_len):
        idx = cipher_idxs[i]
        ltr = pt[i]
        idx_letters[idx].add(ltr)

    n_conflicts = sum(1 for letters in idx_letters.values() if len(letters) > 1)
    return n_conflicts, idx_letters, length_match, aligned_len


def reverse_consistency(idx_letters):
    """Check the reverse: does each letter map to ≤K cipher symbols?
    Returns dict {letter: set(cipher_idxs)}, max symbols per letter."""
    letter_idxs = defaultdict(set)
    for idx, letters in idx_letters.items():
        for ltr in letters:
            letter_idxs[ltr].add(idx)
    max_symbols = max((len(s) for s in letter_idxs.values()), default=0)
    return letter_idxs, max_symbols


def main():
    print("Move 76b: substitution-consistency test for prior decryptions\n")
    print(f"Cipher length: {N} symbols")
    print(f"Distinct cipher indices: {len(set(CT_IDXS))}")
    print()

    candidates = list(PRIOR_DECRYPTIONS.items()) + [
        ("THIS PAPER (Italian)", THIS_PAPER),
    ]

    rows = []
    print("=" * 88)
    print("Per-candidate analysis")
    print("=" * 88)

    for name, plaintext in candidates:
        pt = normalize(plaintext)
        n_pt = len(pt)
        n_conflicts, idx_letters, length_match, aligned_len = align_substitution(
            plaintext, CT_IDXS)

        # Coverage: how many cipher indices are mapped by the prior reading?
        n_indices_total = len(set(CT_IDXS))
        n_indices_covered = sum(1 for idx in set(CT_IDXS) if idx in idx_letters)
        coverage_pct = n_indices_covered / n_indices_total

        # Reverse consistency
        letter_idxs, max_symbols_per_letter = reverse_consistency(idx_letters)

        # Number of indices with single letter (bijective at that index)
        n_indices_bijective = sum(1 for letters in idx_letters.values()
                                    if len(letters) == 1)

        # Pass criteria
        is_substitution = (length_match and n_conflicts == 0 and max_symbols_per_letter == 1)
        is_homophonic = (length_match and n_conflicts == 0 and max_symbols_per_letter > 1)
        valid_decryption = is_substitution or is_homophonic

        print(f"\n  {name}:")
        print(f"    Plaintext length (post-normalization): {n_pt}")
        print(f"    Length match cipher (87)?: {length_match}")
        print(f"    Aligned positions: {aligned_len}")
        print(f"    Cipher indices covered: {n_indices_covered}/{n_indices_total} "
              f"({coverage_pct:.0%})")
        print(f"    Indices with conflicts (multiple letters): {n_conflicts}")
        print(f"    Indices with single letter (bijective): {n_indices_bijective}")
        print(f"    Max symbols per letter (homophony degree): {max_symbols_per_letter}")
        print(f"    Valid substitution decryption?: {is_substitution}")
        print(f"    Valid homophonic decryption?: {is_homophonic}")

        # Show specific conflict examples
        if n_conflicts > 0:
            print(f"    Sample conflicts:")
            for idx, letters in list(idx_letters.items())[:5]:
                if len(letters) > 1:
                    print(f"      idx {idx}: maps to {sorted(letters)}")

        rows.append({
            "name": name,
            "plaintext_length": n_pt,
            "length_match_87": length_match,
            "aligned_positions": aligned_len,
            "indices_covered": n_indices_covered,
            "indices_total": n_indices_total,
            "coverage_pct": coverage_pct,
            "n_conflicts": n_conflicts,
            "n_indices_bijective": n_indices_bijective,
            "max_symbols_per_letter": max_symbols_per_letter,
            "valid_substitution": is_substitution,
            "valid_homophonic": is_homophonic,
            "valid_decryption": valid_decryption,
        })

    # ===== Summary table =====
    print()
    print("=" * 88)
    print("Summary table — substitution-consistency results")
    print("=" * 88)
    print()
    print(f"  {'Name':<26}  {'len':>4}  {'len=87':>7}  {'cover':>6}  "
          f"{'conf':>5}  {'maxhom':>7}  {'valid?':>7}")
    for r in rows:
        print(f"  {r['name']:<26}  {r['plaintext_length']:>4}  "
              f"{('YES' if r['length_match_87'] else 'no'):>7}  "
              f"{r['indices_covered']:>3}/{r['indices_total']:<2}  "
              f"{r['n_conflicts']:>5}  {r['max_symbols_per_letter']:>7}  "
              f"{('YES' if r['valid_decryption'] else 'NO'):>7}")

    # ===== Verdict =====
    print()
    print("=" * 88)
    print("Verdict")
    print("=" * 88)
    print()
    n_valid_prior = sum(1 for r in rows[:4] if r['valid_decryption'])
    paper_valid = rows[4]['valid_decryption']

    print(f"  Prior decryptions that constitute a valid")
    print(f"  bijective or homophonic substitution: {n_valid_prior}/4")
    print(f"  THIS PAPER's reading: {('VALID' if paper_valid else 'invalid')}")
    print()
    print(f"  Section 3 conclusion (substitution-consistency framing):")
    if n_valid_prior == 0 and paper_valid:
        print(f"  ✓ STRONG: 0/4 prior readings are valid substitution decryptions;")
        print(f"    THIS PAPER's reading is a valid (homophonic) decryption.")
    elif n_valid_prior < 2 and paper_valid:
        print(f"  ✓ MODERATE: most prior readings fail substitution-consistency;")
        print(f"    THIS PAPER's reading passes.")
    else:
        print(f"  ⚠ Investigate before claiming Section 3.")

    # ===== Save =====
    csv_path = DATA / "move76b_substitution_consistency.csv"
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
