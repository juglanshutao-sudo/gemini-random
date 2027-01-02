# Exact Shapley vs KernelSHAP vs Permutation Feature Attribution Engine

- **Batch / Slot**: `20261231-g30t` / `P14`
- **Category**: `D` (Interactive / AI / Systems)
- **Stage**: `V3` (Verified)
- **Entry Point**: `src/shap_engine.py`

## Overview

Zero-dependency NumPy feature attribution engine implementing Exact Shapley (2^M coalitions), constrained weighted-least-squares KernelSHAP, and antithetic Permutation SHAP with efficiency-axiom verification and convergence diagnostics.

## Core Mechanism

Exact Shapley baseline, KKT-constrained WLS KernelSHAP with unbiased uniform coalition sampling + exact Shapley kernel weights (eliminating double-weighting bias), antithetic permutation sampling, and edge-case guards for M=1 and small sample budgets.

## Reference Projects & Gap Analysis

- https://github.com/iancovert/sage/
- https://github.com/mayer79/LightSHAP
- https://github.com/ModelOriented/kernelshap

**Gap Analysis**: Full SHAP libraries hide the WLS kernel-weighting and efficiency-constraint mechanics behind heavy C++/tree dependencies. This clean NumPy engine exposes exact Shapley, KernelSHAP, and Permutation SHAP side-by-side with mathematically verified convergence.

## Key Verified Results

- Satisfies Shapley efficiency (`sum(phi) == f(x) - E[f(X)]`) to machine precision (`< 1e-12`) across linear, interaction, and `M=1` models.
- **3/3 Python unit tests passing**.

## V0–V3 Iteration Summary

- **V0**: Registered slot `P14` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (1 independent systems & interactive QA reviewer (R5)) followed by targeted fixes: Fixed `m==1` and `n_samples < 2` crash edge cases and eliminated double-weighted importance sampling bias in KernelSHAP so Monte Carlo estimates remain unbiased against Exact Shapley.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
