# Numerical Differentiation Stencils Benchmark (Forward vs Central-2 vs Central-4 vs Complex-Step)

- **Batch / Slot**: `20261231-g29r` / `P04`
- **Category**: `F` (Exploration R&D)
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/benchmark.py`

## Overview

Empirical study of truncation error vs IEEE-754 subtractive cancellation across 31 logarithmic step sizes (h=1e-16..1e-1, median over 5 x0 points) comparing Forward O(h), Central-2 O(h^2), Central-4 O(h^4), and Complex-Step O(h^2), plus noisy and large-|x|=1e6 caveats.

## Core Mechanism

Exact 1st/2nd/4th-order real stencils and holomorphicity-checked Complex-Step derivative with empirical truncation slope fitting, per-call latency measurement, and explicit float64-exact (0.0) floor visualization.

## Benchmark Visualization

![Benchmark](assets/benchmark.png)

## Key V2 Adversarial Review Remediations

Verified empirical truncation slopes (1.01, 2.00, 3.98, 2.00) and large-|x|=1e6 failure of unscaled Central-2 (err=0.937 vs Complex-Step 1.11e-16); enforced holomorphicity TypeError guard on abs(x) and moved legend outside above subplots.

## Verified Reference Projects & Gap Analysis

- https://github.com/scipy/scipy/blob/master/scipy/optimize/_numdiff.py
- https://github.com/scipy/scipy/issues/17059
- https://github.com/scipy/scipy/blob/main/scipy/optimize/_optimize.py

**Gap Addressed**: Built as a self-contained, zero-ambiguity, strictly validated implementation with automated unit tests, reproducible multi-seed empirical benchmarks & visual charts, and independent adversarial review remediation logs.

## Verification

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
