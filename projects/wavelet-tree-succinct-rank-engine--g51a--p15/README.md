# Wavelet Tree Succinct Access / Rank / Select / Quantile / Range-Frequency Engine

> Batch `20270102-g51a` · Slot `P15` · Category `G` · Status `V3`

Pure-Python Wavelet Tree succinct data structure supporting O(log sigma) access, rank, select, k-th smallest range quantile, and 2D orthogonal range-frequency queries over arbitrary integer alphabets.

## Key Findings & Verification
- **Outcome**: Matches brute-force oracle across randomized access, rank, select, quantile, and range_freq queries over negative and positive alphabets.
- **Automated Verification**: `2/2 unittest`
- **Adversarial Review & V2 Remediation**: Audited by R5 QA. V2 implemented the missing WaveletTree.select(val, kth) method and blocked bool arguments in rank/select; 2/2 unit tests pass.

## Reference Projects & Gap Analysis
- **[SDSL-lite Wavelet Trees](https://github.com/simongog/sdsl-lite)**: SDSL-lite requires C++ templates; our pure-Python implementation exposes readable prefix-bitvector Wavelet Tree internals with full access/rank/select/quantile/range_freq API.
- **[Navarro (2014) Wavelet Trees for All](https://users.dcc.uchile.cl/~gnavarro/ps/jda14.pdf)**: Survey presents theory; our engine delivers verified executable Python code tested against brute-force randomized oracles.
- **[CP-Algorithms Wavelet Tree](https://cp-algorithms.com/)**: Competitive snippets often omit `select()` and negative-integer alphabet compression; our engine supports both cleanly.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
