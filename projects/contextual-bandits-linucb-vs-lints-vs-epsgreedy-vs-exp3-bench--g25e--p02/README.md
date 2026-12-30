# Contextual Bandits Benchmark: LinUCB vs Discounted-LinUCB vs Cholesky LinTS vs EXP3

> Batch `20261231-g25e` · Slot `P02` · Domain `E` · Category `exploration` · Stage `V3`

## Overview
20-seed contextual bandit benchmark comparing LinUCB, Discounted-LinUCB (D-LinUCB), Cholesky Linear Thompson Sampling (LinTS), and context-free EXP3 under stationary low-noise, high-noise (sigma=0.5), and abrupt preference drift (t=300) regimes.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
python3 src/benchmark.py  # regenerates data/metrics.json & assets/benchmark.png
```

## Benchmark Visualization
![Benchmark Chart](assets/benchmark.png)

## V2 Adversarial Review Highlights

- Removed reward clipping bias against unclipped oracle means so E[r|x] == true_means exactly.
- Added Discounted-LinUCB (D-LinUCB, gamma=0.985) so a context-aware non-stationary learner cleanly wins the abrupt preference drift regime.
- Replaced per-step multivariate_normal SVD in LinTS with Cholesky sampling and noise-calibrated exploration scale v = max(0.25, 0.65*sigma).
- Expanded from 10 to 20 independent SeedSequence runs with median, IQR, ddof=1 SD, runtime IQR, and annotated drift marker.

## Authoritative References

- [Li, Chu, Langford & Schapire (WWW 2010), A Contextual-Bandit Approach to Personalized News Article Recommendation](https://arxiv.org/abs/1003.0146)
- [Agrawal & Goyal (ICML 2013), Thompson Sampling for Contextual Bandits with Linear Payoffs](https://proceedings.mlr.press/v28/agrawal13.html)
- [Auer et al. (2002), The Nonstochastic Multiarmed Bandit Problem (SIAM J. Comput.)](https://epubs.siam.org/doi/10.1137/S0097539701398375)
- [Multi-armed bandit — Wikipedia](https://en.wikipedia.org/wiki/Multi-armed_bandit)
