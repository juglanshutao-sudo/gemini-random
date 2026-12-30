# Matrix Exponential Action exp(A)v Benchmark (Taylor vs Taylor+S&S vs Pade[6/6]+S&S vs EigDecomp vs Krylov)

- **Batch / Slot**: `20261231-g29r` / `P03`
- **Category**: `F` (Exploration R&D)
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/benchmark.py`

## Overview

Controlled apples-to-apples benchmark of matrix exponential action exp(A)v across Symmetric, Skew-Orthogonal, Near-Defective Jordan, and High-Norm (5x) families (12 seeds, n=16) plus n=16..128 scaling (20 reps, IQR bands).

## Core Mechanism

Unscaled Taylor(24), Higham-scaled Taylor+S&S, diagonal [6/6] Pade+S&S, overflow-guarded EigDecomp, and double-pass MGS reorthogonalized Arnoldi Krylov(m=16) action.

## Benchmark Visualization

![Benchmark](assets/benchmark.png)

## Key V2 Adversarial Review Remediations

Unified all 5 methods on apples-to-apples exp(A)v action; added Taylor+S&S and double-pass MGS reorthogonalization (NearDefective Krylov error plunged from 7.85e-4 to 6.00e-16); at n=128 Krylov(m=16) runs in 0.769 ms (2.3x faster than Pade6+S&S, 19.2x faster than EigDecomp).

## Verified Reference Projects & Gap Analysis

- https://github.com/scipy/scipy/blob/main/scipy/linalg/_expm_frechet.py
- https://github.com/rngantner/Pade_PyCpp
- https://scipy.github.io/devdocs/reference/generated/scipy.sparse.linalg.expm.html

**Gap Addressed**: Built as a self-contained, zero-ambiguity, strictly validated implementation with automated unit tests, reproducible multi-seed empirical benchmarks & visual charts, and independent adversarial review remediation logs.

## Verification

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
