# Paper

```bash
make            # builds paper.pdf
make clean      # removes .aux/.bbl/.blg/.log/.out/.toc
make rebuild    # clean + build
```

## Files

- `paper.tex` — main LaTeX document (single-file, all sections inline)
- `refs.bib` — BibTeX bibliography
- `Dorabella-cipher-image.png` — cipher scan for Figure 1 (public domain, Wikimedia Commons)
- `figures/fig1_cipher.pdf` — cipher scan rendered for inclusion
- `figures/fig2_netsignal_distribution.pdf` — net_signal histogram (locked vs matched-budget vs real Italian)
- `figures/fig3_cipher_morphemes.pdf` — 87-char plaintext under BASE_MAPPING with morphemes annotated
- `Makefile` — `pdflatex` → `bibtex` → `pdflatex` × 2

## Regenerate figures and table data

See the [root README](../README.md) — the figure scripts and the three table-data scripts live in [`../scripts/`](../scripts/).

## Submission target

*Cryptologia* (Taylor & Francis). The journal's preferred LaTeX class is `interact.cls`; the current paper uses `article` as a portable approximation. To target *Cryptologia* directly, replace `\documentclass{article}` with `\documentclass{interact}` and obtain `interact.cls` from the journal's submission package.
