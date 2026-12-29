# MCMC Convergence Lab (Random-Walk Metropolis-Hastings vs HMC) (`P13`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `E`
- **Entrypoint**: `mcmc_lab.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 3

## Overview
Exploratory R&D study comparing Random-Walk Metropolis-Hastings (RWMH) vs Hamiltonian Monte Carlo (HMC) on an ill-conditioned 2D correlated Gaussian (rho=0.98) and a bimodal double-well energy barrier (10 seeds).

## Exploratory R&D Verdict
- **Official Verdict**: `有条件成立`
- **3-Reviewer Audit Summary**: 3-Reviewer Unanimous Verdict: 有条件成立. Baseline run gives HMC 30.825 vs RWMH 5.265 ESS/1k (5.86x >= 5x) and bimodal trapping imbalance 0.500 vs RWMH 0.044. However, Reviewer C's step-size sweep showed baseline RWMH (step_std=0.28, acc=0.493) was under-stepped: tuned RWMH (0.50–0.70, acc 0.23–0.31) reaches 9.32–11.36 ESS/1k (cutting baseline HMC lead to 2.7–3.3x), while tuned HMC (eps=0.20) reaches 70.25 ESS/1k (6.2x) before collapsing at eps>=0.30. H2 bimodal trapping holds robustly across eps=0.05..0.80.
- **Reproducible Artifacts**: `results/summary.json` and `results/*_benchmark.png`

## V2 → V3 Independent Review & Hardening
3-Reviewer Unanimous Verdict: 有条件成立. Baseline run gives HMC 30.825 vs RWMH 5.265 ESS/1k (5.86x >= 5x) and bimodal trapping imbalance 0.500 vs RWMH 0.044. However, Reviewer C's step-size sweep showed baseline RWMH (step_std=0.28, acc=0.493) was under-stepped: tuned RWMH (0.50–0.70, acc 0.23–0.31) reaches 9.32–11.36 ESS/1k (cutting baseline HMC lead to 2.7–3.3x), while tuned HMC (eps=0.20) reaches 70.25 ESS/1k (6.2x) before collapsing at eps>=0.30. H2 bimodal trapping holds robustly across eps=0.05..0.80.

## References
- [Neal (2011) MCMC Using Hamiltonian Dynamics (Handbook of Markov Chain Monte Carlo)](https://arxiv.org/abs/1206.1901)
- [Betancourt (2017) A Conceptual Introduction to Hamiltonian Monte Carlo](https://arxiv.org/abs/1701.02434)
- [Roberts, Gelman & Gilks (1997) Weak Convergence and Optimal Scaling of Random Walk Metropolis Algorithms](https://projecteuclid.org/journals/annals-of-applied-probability/volume-7/issue-1/Weak-convergence-and-optimal-scaling-of-random-walk-Metropolis-algorithms/10.1214/aoap/1034625254.full)
