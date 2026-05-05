# Dorabella — paper repository

![Dorabella Cipher (Edward Elgar, 14 July 1897, public domain)](image/Dorabella-cipher-image.png)

Reproducibility materials for **[Calibrated Falsification of Prior Dorabella Decryptions: A Negative Result on Substitution-Consistency and Language Identification](Calibrated_Falsification_of_Prior_Dorabella_Decryptions.pdf)** (M. Ruckman, 2026).

## What the paper reports

1. The only length-matched prior published Dorabella decryption (Packwood 2020) fails substitution-consistency: 15 of 20 distinct cipher symbols would have to encode multiple plaintext letters, with one symbol encoding eight different letters. The two length-mismatched readings (Sams 1970 at 100 chars, Roberts 2009/2013 at 75) are arithmetic-disqualified. Substitution-consistency is proposed as a minimum standard for length-matched strict-substitution claims.
2. Under matched-budget simulated annealing (3,000 random restarts × 8,000 iterations, 30 shuffles), the cipher's best-of-SA dictcollision `net_signal` is +0.150 against a shuffle distribution of +0.310 ± 0.130 — that is, *z = −1.23*, below the shuffle mean. Combined with the prior English/Latin negative results of Hauer 2021 and Wase 2023, no plaintext language tested to date survives calibrated falsification.
3. As a worked example, a 21-letter Italian alphabet (`BASE_MAPPING`) recoverable through lower-depth SA + zero-conflict crib locking + linguistic-constraint propagation produces five middle-frequency Italian content morphemes that do not form a coherent message. We exhibit it as the SA-on-short-cipher false-positive basin a future researcher will encounter.

## Layout

```
Calibrated_Falsification_of_Prior_Dorabella_Decryptions.pdf   the paper (rendered)
image/Dorabella-cipher-image.png                              cipher scan (Wikimedia, public domain)
problem/catalog.py                                            loads the (orientation, count) cipher transcription
scripts/move76*.py                                            Table 1 (plaintext-level calibration) data
scripts/move76b*.py                                           Table 2 (substitution-consistency) data
scripts/move78*.py                                            matched-budget shuffle baseline (load-bearing for §4)
scripts/chi2_header_test.py                                   header/rest orientation chi-square (§5.4)
data/dorabella_*.json                                         cipher transcriptions (Hauer 2021)
data/liszt_fragment_1886.json                                 Liszt-Fragment transcription (control)
data/*_quadgram_logprobs.npz                                  pre-built English + Italian quadgram models
data/_corpus_cache/                                           Italian reference corpora (Manzoni, Dante, Così)
data/move7*_*.csv                                             script outputs (regenerable by re-running scripts)
archive/old_dorabella/                                        earlier exploratory phase + LaTeX source;
                                                              gitignored, not required to reproduce findings
```

## Reproducing the findings

```bash
uv sync   # set up the Python environment
```

| Finding | Command | Time |
|---|---|---|
| Table 1 — plaintext-level calibration | `uv run python scripts/move76_prior_decryption_calibration.py` | seconds |
| Table 2 — substitution-consistency | `uv run python scripts/move76b_substitution_consistency.py` | seconds |
| §4 matched-budget result (z = −1.23) | `uv run python scripts/move78_matched_budget_baseline.py` | **multi-hour** |
| §5.4 header chi-square (χ² = 14.28, p = 0.06) | `uv run python scripts/chi2_header_test.py` | seconds |

Table numbers in the paper are transcribed from the CSVs the move scripts write to `data/`. Re-running a script overwrites its CSV in place; comparing it against `git diff` is a quick reproducibility check. §5.2 morpheme attestation rates (e.g. *mandava* 9 tokens, *piume* 7, *alcun* 86, *dissi* 43, *odio* 35) reproduce by grepping the corpora in [`data/_corpus_cache/`](data/_corpus_cache).

## Dependencies

- Python 3.11
- `numpy`, `matplotlib`, `dictcollision` (all PyPI; pinned in [`pyproject.toml`](pyproject.toml) / [`uv.lock`](uv.lock))
- For `move76` only: a system English wordlist at `/usr/share/dict/words` (present by default on macOS and most Linux distributions; on Debian/Ubuntu install `wamerican`)

## Reproducibility notes

- **Quadgram models.** [`data/quadgram_logprobs.npz`](data/quadgram_logprobs.npz) (English, from NLTK Brown) and [`data/italian_quadgram_logprobs.npz`](data/italian_quadgram_logprobs.npz) (from Manzoni + Dante + *Così fan tutte*) are checked-in pre-built artefacts. The build scripts (`prepare_corpora.py` for English, `build_italian_quadgrams.py` for Italian) live in `archive/old_dorabella/scripts/`; the corpora they consume are public-domain and stable, so the builds are deterministic.
- **Move 78 runtime.** `move78_matched_budget_baseline.py` runs full simulated annealing (3,000 random restarts × 8,000 iterations) on the cipher and on each of 30 shuffles — expect a multi-hour single-core run. The shipped [`data/move78_matched_budget_baseline.csv`](data/move78_matched_budget_baseline.csv) is the output the paper's §4 number references.
- **Cipher source.** The transcription is from Hauer et al. 2021 (Zenodo deposit, DOI [10.5281/zenodo.4819086](https://doi.org/10.5281/zenodo.4819086)). The cipher scan in [`image/Dorabella-cipher-image.png`](image/Dorabella-cipher-image.png) is public-domain (Wikimedia Commons).
- **LaTeX source.** The `paper.tex` source, BibTeX file, and figure-generation scripts that produced the rendered PDF live in `archive/old_dorabella/paper/` and `archive/old_dorabella/scripts/figures/`. They are not required to reproduce any finding (the paper's numbers come from the scripts in [`scripts/`](scripts), and the rendered PDF at the project root is the public artefact).
