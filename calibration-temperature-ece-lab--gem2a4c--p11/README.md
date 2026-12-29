# Post-Hoc Probability Calibration under i.i.d. Overconfidence vs Covariate Shift Lab

- **Project ID**: `calibration-temperature-ece-lab--gem2a4c--p11`
- **Batch**: `20261230-gem-2a4c` (`P11`, Category `E`)
- **Entrypoint**: `calib_lab.py`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `3`

## Summary
12-seed exploratory benchmark comparing Uncalibrated, Temperature Scaling, Vector Scaling, and Laplace-smoothed Histogram Binning on 10-class overconfident logits (gamma=2.6) and noise-shifted OOD inputs (noise_sd=1.6).

## Official Scientific Verdict
**`成立`** (3 independent reviewers audited code, fairness, and `results.json`; visual chart verified in `benchmark_plot.png`).

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: All 3 Independent Reviewers (A, B, C) flagged a CRITICAL DGP bug in V1 where gamma=2.6 was near Bayes-optimal mu=2.35 (T*=1.106), weak unsmoothed Histogram Binning, and inaccurate +60% variance wording.
- **V3**: Fixed DGP to apply gamma=2.6 overconfidence onto exact Bayes-optimal base logits (mean fitted T=2.595), added Laplace-smoothed Histogram Binning and exact per-seed accuracy checks. Re-ran 12 seeds: i.i.d. ECE cut 85.26% (0.1465->0.0216), exact accuracy preserved (0.7744), NLL beats Hist Binning (0.6652 vs 0.8774), OOD shift ECE explodes 12.82x (0.0216->0.2769). Verdict: 成立.

## Authoritative References
- [Guo, Pleiss, Sun & Weinberger (2017) On Calibration of Modern Neural Networks, ICML](https://arxiv.org/abs/1706.04599)
- [Ovadia et al. (2019) Can You Trust Your Model's Uncertainty? Evaluating Predictive Uncertainty Under Dataset Shift, NeurIPS](https://arxiv.org/abs/1906.02530)
- [Kull et al. (2019) Beyond Temperature Scaling: Obtaining Well-Calibrated Multiclass Probabilities with Dirichlet Calibration, NeurIPS](https://arxiv.org/abs/1910.12656)
