# Exploratory Lab: Derivative-Free vs Quasi-Newton Optimization (Nelder-Mead vs BFGS vs Armijo GD)

- **Project ID**: `nelder-mead-vs-bfgs-optim-lab--gem13f2--p11`
- **Batch**: `20261230-gem-13f2` (`P11`)
- **Category**: `E` — 探索研发与对照实验
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `3`

## Overview

12-seed optimization benchmark comparing analytic BFGS, Armijo Gradient Descent, and Nelder-Mead on 6D Rosenbrock plus noisy 6D quadratic stress (sigma=0.05). BFGS hits 66.7% global convergence (4 local-min traps at f≈3.97) with 25.2% fewer calls than Nelder-Mead (H1 failed); under noise, Nelder-Mead cuts true error by 97.09% vs FD-BFGS (H2 passed). Official verdict: 部分成立.

## Official Exploratory Verdict

- **Official Verdict**: `部分成立` (unanimous across 3 independent reviewers)
- **Artifacts**: `results.json`, `benchmark_plot.png` (12 seeds, V3 verified)

![Benchmark Plot](benchmark_plot.png)

## How to Run

```bash
python3 optim_lab.py --self-test
```

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `optim_lab.py` and passed initial syntax/unit tests.
- **V2**: Audited by 3 independent read-only subagent reviewer(s).
- **V3**: Added matching ||g||^2 < 1e-18 gradient-norm stopping in bfgs_optimize (cutting BFGS mean calls from 1439 to 795 by cleanly halting 4 local-min traps), logged local_min_trap_count, and reported unrounded scientific mean_true_f on noisy quadratic.

## References

- [Nocedal, J. & Wright, S. J. (2006) Numerical Optimization, 2nd Ed. — Ch. 6 Quasi-Newton Methods](https://doi.org/10.1007/978-0-387-40065-5)
- [Lagarias, J. C. et al. (1998) Convergence Properties of the Nelder-Mead Simplex Method — SIAM J. Optim.](https://doi.org/10.1137/S1052623496303470)
- [Kok, S. & Sandrock, C. (2009) Locating and Characterizing the Stationary Points of the Extended Rosenbrock Function — Evolutionary Computation](https://doi.org/10.1162/evco.2009.17.3.437)
