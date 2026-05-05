# Dorabella — paper repository

Reproducibility materials for *Calibrated Falsification of Prior Dorabella Decryptions: A Negative Result on Substitution-Consistency and Language Identification* (M. Ruckman, 2026).

The paper sits in [`paper/`](paper/); the rendered PDF is [`paper/paper.pdf`](paper/paper.pdf).

## What the paper reports

1. The only length-matched prior published Dorabella decryption ([Packwood 2020](paper/refs.bib)) fails substitution-consistency: 15 of 20 distinct cipher symbols would have to encode multiple plaintext letters, with one symbol encoding eight different letters. The two length-mismatched readings (Sams 1970 at 100 chars, Roberts 2009/2013 at 75) are arithmetic-disqualified. Substitution-consistency is proposed as a minimum standard for length-matched strict-substitution claims.
2. Under matched-budget simulated annealing (3,000 random restarts × 8,000 iterations, 30 shuffles), the cipher's best-of-SA dictcollision `net_signal` is +0.150 against a shuffle distribution of +0.310 ± 0.130 — that is, *z = −1.23*, below the shuffle mean. Combined with the prior English/Latin negative results of [Hauer 2021](paper/refs.bib) and [Wase 2023](paper/refs.bib), no plaintext language tested to date survives calibrated falsification.
3. As a worked example, a 21-letter Italian alphabet (`BASE_MAPPING`) recoverable through lower-depth SA + zero-conflict crib locking + linguistic-constraint propagation produces five middle-frequency Italian content morphemes that do not form a coherent message. We exhibit it as the SA-on-short-cipher false-positive basin a future researcher will encounter.

## Layout

```
paper/                          LaTeX source, refs.bib, Makefile, figures, paper.pdf
problem/catalog.py              loads the (orientation, count) cipher transcription
scripts/figures/                fig1, fig2, fig3 generation
scripts/move76*.py              Table 1 (plaintext-level calibration) data
scripts/move76b*.py             Table 2 (substitution-consistency) data
scripts/move78*.py              matched-budget shuffle baseline (load-bearing for §4)
scripts/chi2_header_test.py     header/rest orientation chi-square (§5.4)
data/dorabella_*.json           cipher transcriptions (Hauer 2021)
data/liszt_fragment_1886.json   Liszt-Fragment transcription (control)
data/*_quadgram_logprobs.npz    pre-built English + Italian quadgram models
data/_corpus_cache/             Italian reference corpora (Manzoni, Dante, Così)
data/move7*_*.csv               script outputs (regenerable by re-running scripts)
archive/old_dorabella/          earlier exploratory phase (~75 analysis moves);
                                gitignored, not required to rebuild the paper
```

## Quick start

```bash
uv sync                  # set up the Python environment
cd paper && make         # build paper.pdf from the checked-in figure PDFs
```

That alone reproduces the paper as a build artefact. To rebuild figures and tables from scratch see below.

## Reproducing the findings

| Finding | Command | Time |
|---|---|---|
| Figure 1 — cipher scan | `uv run python scripts/figures/fig1_cipher.py` | seconds |
| Figure 2 — net_signal histogram | `uv run python scripts/figures/fig2_netsignal.py` | ~1 minute |
| Figure 3 — morpheme reading | `uv run python scripts/figures/fig3_cipher_morphemes.py` | seconds |
| Table 1 — plaintext-level calibration | `uv run python scripts/move76_prior_decryption_calibration.py` | seconds |
| Table 2 — substitution-consistency | `uv run python scripts/move76b_substitution_consistency.py` | seconds |
| §4 matched-budget result (z = −1.23) | `uv run python scripts/move78_matched_budget_baseline.py` | **multi-hour** |
| §5.4 header chi-square (χ² = 14.28, p = 0.06) | `uv run python scripts/chi2_header_test.py` | seconds |
| paper.pdf | `cd paper && make` | seconds |

Table numbers in `paper/paper.tex` are transcribed from the CSVs the move scripts write to `data/`. Re-running the scripts overwrites the CSVs in place; comparing them against `git diff` is a quick reproducibility check.

## Dependencies

- Python 3.11
- `numpy`, `matplotlib`, `dictcollision` (all PyPI; pinned in [`pyproject.toml`](pyproject.toml) / [`uv.lock`](uv.lock))
- TeX Live (for `pdflatex` + `bibtex`)
- For `move76` only: a system English wordlist at `/usr/share/dict/words` (present by default on macOS and most Linux distributions; on Debian/Ubuntu install `wamerican`)

## Reproducibility notes

- **Quadgram models.** [`data/quadgram_logprobs.npz`](data/quadgram_logprobs.npz) (English, from NLTK Brown) and [`data/italian_quadgram_logprobs.npz`](data/italian_quadgram_logprobs.npz) (from Manzoni + Dante + *Così fan tutte*) are checked-in pre-built artefacts. The build scripts (`prepare_corpora.py` for English, `build_italian_quadgrams.py` for Italian) live in `archive/old_dorabella/scripts/`; the corpora they consume are public-domain and stable, so the builds are deterministic. Reviewers who want to verify the build can `mv` those scripts back; reviewers who don't can use the shipped models.
- **Move 78 runtime.** `move78_matched_budget_baseline.py` is the load-bearing script for §4. It runs full simulated annealing (3,000 random restarts × 8,000 iterations) on the cipher and on each of 30 shuffles — expect a multi-hour single-core run. The shipped [`data/move78_matched_budget_baseline.csv`](data/move78_matched_budget_baseline.csv) is the output the paper's figures and the §4 number reference.
- **Cipher source.** The transcription is from [Hauer et al. 2021](paper/refs.bib) (`hauer2021_dataset` Zenodo deposit, DOI 10.5281/zenodo.4819086). The cipher scan in [`paper/Dorabella-cipher-image.png`](paper/Dorabella-cipher-image.png) is public-domain (Wikimedia Commons).
- **Archive.** `archive/old_dorabella/` contains the ~75 exploratory analysis moves that preceded the paper, plus the earlier working documents (`findings.md`, `INTERPRETATION.md`, `METHODOLOGY.md`). It is not required to rebuild any paper artefact and is excluded from the git repository via [`.gitignore`](.gitignore).
