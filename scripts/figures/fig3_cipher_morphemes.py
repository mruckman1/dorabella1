"""Figure 3: 87-character plaintext with morphemes annotated.

Revision: drop the header/footer shaded callouts (the chi-square claim
is borderline under multi-test correction; the figure should not visually
emphasize a non-finding). Add the original cipher's punctuation mark
(dot) at its actual position between cipher chars 61 and 62. Reduce
morpheme labels to a single line below the character row to avoid
collision with the previous header/footer callouts.

Output: paper/figures/fig3_cipher_morphemes.pdf
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

REPO = Path(__file__).resolve().parent.parent.parent
OUT = REPO / "paper" / "figures" / "fig3_cipher_morphemes.pdf"

PLAIN = "avloccrospmandavaacvvadipiumerarciostolaalcunramacoendissimelecoeldoquelaconeuovuecodio"

# (start, end_exclusive, label, kind)
# kind: morpheme | morpheme_borderline | morpheme_uncertain
MORPHEMES = [
    (2, 4, "lo", "morpheme"),
    (10, 17, "mandava", "morpheme"),
    (20, 24, "vadi", "morpheme_borderline"),
    (24, 29, "piume", "morpheme"),
    (30, 34, "arci", "morpheme_uncertain"),
    (35, 40, "stola", "morpheme"),
    (40, 45, "alcun", "morpheme"),
    (46, 49, "ama", "morpheme"),
    (49, 51, "co", "morpheme"),
    (51, 53, "en", "morpheme_borderline"),
    (53, 58, "dissi", "morpheme"),
    (58, 62, "mele", "morpheme"),
    (62, 64, "co", "morpheme"),
    (64, 66, "el", "morpheme"),
    (66, 68, "do", "morpheme"),
    (68, 72, "quel", "morpheme"),
    (72, 77, "acone", "morpheme_borderline"),
    (83, 87, "odio", "morpheme"),
]

SEPARATORS = [29, 34, 45]
DOT_AFTER = 61  # original cipher punctuation between pos 61 and pos 62

COLOR_MORPHEME = "#1976d2"
COLOR_BORDERLINE = "#f57c00"
COLOR_UNCERTAIN = "#d32f2f"
COLOR_SEP = "#bdbdbd"
COLOR_RESIDUE = "#757575"


def main():
    print("Generating Figure 3: cipher with morphemes annotated")

    fig, ax = plt.subplots(figsize=(11.5, 3.0))

    char_w = 0.13
    char_h = 0.35
    y_chars = 0.5

    occupied = [False] * len(PLAIN)
    color_for_char = [COLOR_RESIDUE] * len(PLAIN)

    for start, end, label, kind in MORPHEMES:
        if kind == "morpheme_borderline":
            color = COLOR_BORDERLINE
        elif kind == "morpheme_uncertain":
            color = COLOR_UNCERTAIN
        else:
            color = COLOR_MORPHEME
        for i in range(start, end):
            occupied[i] = True
            color_for_char[i] = color

    for p in SEPARATORS:
        color_for_char[p] = COLOR_SEP

    # Render each character
    for i, ch in enumerate(PLAIN):
        x = i * char_w
        c = color_for_char[i]
        weight = 'bold' if (occupied[i] and i not in SEPARATORS) else 'normal'
        ax.text(x + char_w / 2, y_chars + char_h / 2,
                 ch.upper() if (occupied[i] and i not in SEPARATORS) else ch,
                 ha='center', va='center', fontsize=12, color=c,
                 family='monospace', weight=weight)

        # Insert original-cipher dot mark immediately after pos 61
        if i == DOT_AFTER:
            dot_x = (i + 1) * char_w
            ax.text(dot_x, y_chars + char_h / 2, "·",
                     ha='center', va='center', fontsize=18, color='black',
                     family='serif', weight='bold')

    # Position numbers below
    for i in range(0, len(PLAIN), 5):
        ax.text(i * char_w + char_w / 2, y_chars - 0.20, str(i),
                 ha='center', fontsize=6, color='#9e9e9e')

    # Morpheme labels above — staggered into 2 rows to avoid collisions
    label_row_a_y = y_chars + 0.55
    label_row_b_y = y_chars + 0.90
    last_a_end = -100  # x-position of last 'a' label end
    last_b_end = -100  # x-position of last 'b' label end

    for start, end, label, kind in MORPHEMES:
        if kind == "morpheme_borderline":
            color = COLOR_BORDERLINE
        elif kind == "morpheme_uncertain":
            color = COLOR_UNCERTAIN
        else:
            color = COLOR_MORPHEME
        x_center = (start + (end - start) / 2) * char_w
        # estimate label width
        label_w = len(label) * char_w * 0.7

        # try row A first; if collision, use row B
        if x_center - label_w / 2 > last_a_end + 0.05:
            y = label_row_a_y
            last_a_end = x_center + label_w / 2
        else:
            y = label_row_b_y
            last_b_end = x_center + label_w / 2

        ax.text(x_center, y, label,
                 ha='center', fontsize=8, color=color, weight='bold',
                 family='serif')
        # leader line
        ax.plot([x_center, x_center], [y_chars + char_h + 0.02, y - 0.04],
                 color=color, linewidth=0.4, alpha=0.5)

    # Separator labels
    for p in SEPARATORS:
        ax.text(p * char_w + char_w / 2, y_chars - 0.06, "[sep]",
                 ha='center', fontsize=6.5, color=COLOR_SEP, style='italic')

    # Legend
    legend_elems = [
        mpatches.Patch(color=COLOR_MORPHEME, label='well-attested'),
        mpatches.Patch(color=COLOR_BORDERLINE, label='below-floor / disputed'),
        mpatches.Patch(color=COLOR_UNCERTAIN, label='segmentation-uncertain'),
        mpatches.Patch(color=COLOR_SEP, label='separator marker'),
        mpatches.Patch(color=COLOR_RESIDUE, label='unrecognized residue'),
    ]
    ax.legend(handles=legend_elems, loc='lower center',
              bbox_to_anchor=(0.5, -0.40), ncol=5, fontsize=8, frameon=False)

    ax.set_xlim(-0.3, len(PLAIN) * char_w + 0.3)
    ax.set_ylim(0, label_row_b_y + 0.25)
    ax.set_aspect('equal')
    ax.axis('off')

    plt.tight_layout()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUT, format='pdf', bbox_inches='tight')
    print(f"  Wrote {OUT}")


if __name__ == "__main__":
    main()
