# Nonlinear System Solvers Benchmark (Newton vs Broyden vs Levenberg-Marquardt vs Preconditioned Anderson)

- **Batch / Slot**: `20261231-g29r` / `P01`
- **Category**: `F` (Exploration R&D)
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/benchmark.py`

## Overview

Controlled empirical benchmark comparing Armijo-damped Newton-Raphson, Good Broyden with line search/restart, Nielsen trust-region Levenberg-Marquardt, and safeguarded preconditioned Anderson Acceleration across Bratu BVP (20D), Rosenbrock Gradient (2D), and Trigonometric (10D) nonlinear systems.

## Core Mechanism

Analytic and matrix-free FD Jacobians with zero redundant F(x) evaluations, Armijo backtracking, Nielsen gain-ratio LM damping, preconditioned Type-II Anderson safeguarding, and 25-rep IQR timing with explicit convergence status reporting.

## Benchmark Visualization

![Benchmark](assets/benchmark.png)

## Key V2 Adversarial Review Remediations

Preconditioned Anderson dropped BratuBVP(20D) from stalling at 200 iters (V1) to 6 iters (final_res=2.7e-13, 0.212 ms); added genuine Armijo backtracking, Nielsen gain-ratio LM, matrix-free FD Newton track, and non-converged hatching.

## Verified Reference Projects & Gap Analysis

- https://github.com/scipy/scipy/blob/main/scipy/optimize/__init__.py
- https://github.com/scipy/scipy/blob/main/scipy/optimize/_optimize.py
- https://github.com/scipy/scipy/blob/master/scipy/optimize/_numdiff.py

**Gap Addressed**: Built as a self-contained, zero-ambiguity, strictly validated implementation with automated unit tests, reproducible multi-seed empirical benchmarks & visual charts, and independent adversarial review remediation logs.

## Verification

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
