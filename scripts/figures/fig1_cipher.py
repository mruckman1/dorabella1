"""Figure 1: scan of Elgar's original handwriting from the 14 July 1897 cipher letter.

Source: paper/Dorabella-cipher-image.png
Output: paper/figures/fig1_cipher.pdf
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.image as mpimg
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parent.parent.parent
SCAN = REPO / "paper" / "Dorabella-cipher-image.png"
OUT = REPO / "paper" / "figures" / "fig1_cipher.pdf"


def main():
    print("Generating Figure 1: cipher scan")

    if not SCAN.exists():
        raise FileNotFoundError(f"Cipher scan not found at {SCAN}")
    print(f"  Loading scan: {SCAN}")
    img = mpimg.imread(str(SCAN))
    print(f"  Image dimensions: {img.shape}")

    # Compact figure: render at native resolution to preserve detail
    fig, ax = plt.subplots(figsize=(4, 1.5))
    ax.imshow(img, cmap='gray', interpolation='none')
    ax.axis('off')

    plt.tight_layout()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUT, format='pdf', bbox_inches='tight', dpi=300)
    print(f"  Wrote {OUT}")


if __name__ == "__main__":
    main()
