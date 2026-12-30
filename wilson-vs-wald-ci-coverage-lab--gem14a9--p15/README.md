# Exploratory Lab: Binomial 95% CI Coverage Collapse (Wald vs Wilson Score vs Agresti-Coull vs Clopper-Pearson)

- **Project ID**: `wilson-vs-wald-ci-coverage-lab--gem14a9--p15`
- **Batch**: `20261230-gem-14a9` | **Slot**: `P15` | **Category**: `E (探索研发与对照实验)`
- **Entrypoint**: `binomial_ci_lab.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `3`
- **Official Verdict (3 Independent Reviewers)**: `部分成立`

## Overview

12-seed Monte Carlo + exact Binomial PMF evaluation of 95% CIs at extreme proportions (n=30, p=0.05; n=100, p=0.02). At n=30, p=0.05, Wald collapses to 77.91% and Wilson maintains 93.94%, while Agresti-Coull is 98.42% (>98% H1 upper bound) and Clopper-Pearson holds 98.42% (min seed 98.0%) with Wilson narrowing width by 7.11% (<15% H2 threshold). Official verdict: 部分成立.

## Benchmark Visualization

![Benchmark Plot](benchmark_plot.png)

## V0 → V3 Iteration Log

- **V0**: Verified 0% overlap against 208 historical projects; registered claim on `lab/coordination`.
- **V1**: Built runnable `binomial_ci_lab.py` prototype and passed initial unit/syntax verification.
- **V2**: Audited by 3 independent read-only subagent reviewer(s).
- **V3**: Added exact analytical binom.pmf coverage and expected width alongside 12-seed Monte Carlo results (confirming exact 7.11% Wilson vs CP width cut) plus explicit min/max per-seed coverage telemetry; 3/3 unanimous verdict: 部分成立.

## Authoritative References

- [Brown, L. D., Cai, T. T. & DasGupta, A. (2001) Interval Estimation for a Binomial Proportion — Statistical Science](https://doi.org/10.1214/ss/1009213286)
- [Wilson, E. B. (1927) Probable Inference, the Law of Succession, and Statistical Inference — JASA](https://doi.org/10.1080/01621459.1927.10502953)
- [Agresti, A. & Coull, B. A. (1998) Approximate is Better than 'Exact' for Interval Estimation of Binomial Proportions — The American Statistician](https://doi.org/10.1080/00031305.1998.10480550)
