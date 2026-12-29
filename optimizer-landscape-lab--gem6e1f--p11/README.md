# Optimizer Landscape Lab (SGD vs Momentum vs RMSProp vs Adam on Rosenbrock) (`P11`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `E`
- **Entrypoint**: `optimizer_lab.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 3

## Overview
Exploratory R&D benchmark testing whether Adam beats SGD+Momentum by >=10x on 2D Rosenbrock across 10 seeds and hyperparameter sweeps, plus isotropic quadratic control.

## Exploratory R&D Verdict
- **Official Verdict**: `已否证`
- **3-Reviewer Audit Summary**: 3-Reviewer Verdict: 已否证. Default Adam (lr=0.05) reached mean loss 0.152619 vs SGD+Momentum (lr=0.001) 0.001753 (87x worse, 0.01x ratio). Even after Reviewer C's lr sweep, tuned Adam (lr=0.5: 4.97e-5) beat tuned SGD+Momentum (lr=0.0015: 1.46e-4) by only 2.94x (<10x threshold), and SGD+Momentum at lr=0.002 had 0/10 divergences. Isotropic bowl: SGD 0.000747 vs Adam 0.000448.
- **Reproducible Artifacts**: `results/summary.json` and `results/*_benchmark.png`

## V2 → V3 Independent Review & Hardening
3-Reviewer Verdict: 已否证. Default Adam (lr=0.05) reached mean loss 0.152619 vs SGD+Momentum (lr=0.001) 0.001753 (87x worse, 0.01x ratio). Even after Reviewer C's lr sweep, tuned Adam (lr=0.5: 4.97e-5) beat tuned SGD+Momentum (lr=0.0015: 1.46e-4) by only 2.94x (<10x threshold), and SGD+Momentum at lr=0.002 had 0/10 divergences. Isotropic bowl: SGD 0.000747 vs Adam 0.000448.

## References
- [Kingma & Ba (2015) Adam: A Method for Stochastic Optimization](https://arxiv.org/abs/1412.6980)
- [Wilson et al. (2017) The Marginal Value of Adaptive Gradient Methods in Machine Learning](https://arxiv.org/abs/1705.08292)
- [Rosenbrock (1960) An Automatic Method for Finding the Greatest or Least Value of a Function](https://academic.oup.com/comjnl/article/3/3/175/345501)
