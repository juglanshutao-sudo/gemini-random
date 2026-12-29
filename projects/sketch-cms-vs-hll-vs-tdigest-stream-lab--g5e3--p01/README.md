# Streaming Sketch Lab: CMS vs CMS-CU vs SpaceSaving vs HyperLogLog vs t-Digest

- **Batch / Slot**: `20261230-g5e3` / `P01`
- **Category**: `G` (Exploration R&D)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `src/run_benchmark.py`
- **Visual Verification**: `verified_via_view_file`

## Overview

Equal-byte-budget streaming sketch benchmark comparing Count-Min Sketch, Conservative-Update CMS, SpaceSaving, HyperLogLog, and t-Digest vs Reservoir Sampling across Zipfian heavy hitters, distinct cardinality, and Pareto p99.9 tail quantiles.

## Core Mechanism

Bounded SpaceSaving heap compaction (<=2*cap), TDigest staging buffer budgeted inside total KB + min/max tail interpolation, 5-seed multi-run evaluation, and theoretical HLL 1.04/sqrt(m) reference overlay.

## Verified Results & Findings

Across 5 seeds (Zipf s=1.15, N=25,000), at a tight 2 KB budget CMS-CU achieves 0.00897 ± 0.00153 top-32 relative error vs 0.52202 ± 0.02394 for standard CMS and 1.20214 ± 0.09580 for SpaceSaving (which overflows its small 2 KB counter table). At 16 KB, CMS-CU reaches 0.0 ± 0.0, SpaceSaving 0.00311 ± 0.00121, and CMS 0.02951 ± 0.00284. HyperLogLog at p=12 (4 KB) hits 0.69% ± 0.50% cardinality error, matching 1.04/sqrt(m) theory. On Pareto p99.9 with TDigest's staging buffer strictly budgeted inside the 16 KB cap, t-Digest achieves 1.79% ± 0.73% error vs 25.48% ± 17.27% for Reservoir Sampling.

## V2 Adversarial Review Remediation

- Budgeted TDigest staging buffer inside the declared memory_kb cap so equal-byte comparison against Reservoir Sampling is strictly fair.
- Added bounded SpaceSaving heap compaction (<=2*capacity) and count==0 no-op guard to prevent unbounded stale heap growth.
- Added min_val/max_val tail interpolation and finite-value guard in TDigest.
- Expanded all three tasks to 5 seeds with mean ± 1 SD reporting, clamped exact-0 log-scale floor (1e-4) in plots, and overlaid theoretical HLL 1.04/sqrt(m) curve.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified References

- https://arxiv.org/pdf/2203.14549
- https://arxiv.org/html/2309.12623v2
- https://dmtcs.episciences.org/en/articles/3545
- https://github.com/tdunning/t-digest
- https://github.com/apache/datasketches-python
