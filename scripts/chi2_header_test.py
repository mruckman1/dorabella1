"""Header-vs-rest chi-square test for orientation distribution.

Reproduces the §5.4 number in paper.tex:

    chi^2 = 14.28 (df = 7), uncorrected p = 0.06 via permutation
    over 5000 random consecutive 10-character windows.

The paper does NOT claim a structural distinction; this script is shipped
purely so the cited number is reproducible.

Output: stdout only.
"""
from __future__ import annotations

import random
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from problem.catalog import sample as catalog_sample  # noqa: E402

[d_inst] = catalog_sample("dorabella_only", n=1, rng=random.Random(0))
ORIENTS = [o for o, _c in d_inst["ciphertext"]]
N = len(ORIENTS)


def chi2_partition(positions_a: list[int], positions_b: list[int]) -> tuple[float, int]:
    a = Counter(ORIENTS[p] for p in positions_a)
    b = Counter(ORIENTS[p] for p in positions_b)
    cats = sorted(set(a) | set(b))
    na, nb = sum(a.values()), sum(b.values())
    n = na + nb
    chi2 = 0.0
    for o in cats:
        total = a[o] + b[o]
        exp_a = total * na / n
        exp_b = total * nb / n
        if exp_a > 0:
            chi2 += (a[o] - exp_a) ** 2 / exp_a
        if exp_b > 0:
            chi2 += (b[o] - exp_b) ** 2 / exp_b
    return chi2, len(cats) - 1


def main() -> None:
    header = list(range(0, 10))
    rest = [p for p in range(N) if p not in header]
    chi2_obs, df = chi2_partition(header, rest)
    print(f"Header (positions 0-9) vs rest of cipher:")
    print(f"  chi^2 = {chi2_obs:.2f}, df = {df}")

    n_perms = 5000
    rng = random.Random(110000)
    hits = 0
    for _ in range(n_perms):
        start = rng.randrange(N - 9)
        window = list(range(start, start + 10))
        compl = [p for p in range(N) if p not in window]
        c2, _ = chi2_partition(window, compl)
        if c2 >= chi2_obs:
            hits += 1
    p = hits / n_perms
    print(f"Permutation test ({n_perms} random consecutive 10-char windows):")
    print(f"  P(chi^2 >= {chi2_obs:.2f}) = {p:.4f}")


if __name__ == "__main__":
    main()
