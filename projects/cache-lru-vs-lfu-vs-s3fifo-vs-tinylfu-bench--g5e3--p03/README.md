# Eviction Policy Benchmark: LRU vs LFU-DA vs W-TinyLFU vs S3-FIFO vs Belady-OPT

- **Batch / Slot**: `20261230-g5e3` / `P03`
- **Category**: `G` (Exploration R&D)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `src/run_benchmark.py`
- **Visual Verification**: `verified_via_view_file`

## Overview

Controlled 5-seed steady-state cache eviction benchmark comparing LRU, aged LFU-DA, W-TinyLFU, faithful S3-FIFO, and offline Belady-OPT across Zipf web, scan-heavy, and shifting working-set workloads with explicit per-slot metadata accounting.

## Core Mechanism

Constant Zipf(1.1) popularity across traces, 20% warmup exclusion, faithful S3-FIFO evictS() loop, aged LFU-DA baseline, Belady-OPT upper bound, and explicit metadata bytes/slot (LRU 16B, W-TinyLFU 18.6–19.2B, LFU-DA/S3-FIFO 24B).

## Verified Results & Findings

At 20% cache size (steady-state, 5 seeds): on zipf_web Belady-OPT sets the 72.45% ceiling, with W-TinyLFU 53.50% ± 0.39%, LFU-DA 53.42%, S3-FIFO 53.23%, and LRU 49.38%. On scan_heavy, S3-FIFO leads at 41.52% ± 1.12% over W-TinyLFU 40.20%, LFU-DA 39.33%, and LRU 34.02%. On shifting_ws, S3-FIFO adapts fastest at 51.15% ± 0.38% vs LFU-DA 49.65%, LRU 49.06%, and W-TinyLFU 48.40%.

## V2 Adversarial Review Remediation

- Standardized Zipf(1.1) across all three workloads and excluded the first 20% requests as warmup.
- Added aged LFU-DA and offline Belady-OPT upper bound alongside 5-seed ±1 SD statistics.
- Fixed S3-FIFO evictS() loop to match the SOSP '23 paper and reported explicit metadata bytes/slot per policy.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified References

- https://github.com/Thesys-lab/sosp23-s3fifo
- https://arxiv.org/abs/1512.00727
- https://github.com/1a1a11a/libCacheSim
- https://github.com/ben-manes/caffeine/wiki/Efficiency
