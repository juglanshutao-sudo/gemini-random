# 2D Closest-Pair Benchmark: Brute-Force vs Shamos-Hoey D&C vs Rabin Randomized Grid vs Sweep-Line

- **Batch / Slot**: `20261231-g33w` / `P02`
- **Category**: `F` (Exploration R&D)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Head-to-head computational geometry benchmark comparing exact 2D closest-pair algorithms across uniform, clustered, adversarial vertical-line (Same_X_Degenerate), and jittered lattice point sets.

## Verified Results & Verification Notes

V2 N=400 results (8 seeds): `SweepLine_X` is fastest on `Uniform_Square` (`0.178 ms`) but degenerates 27x to `4.833 ms` (`83,258` ops) on `Same_X_Degenerate`, where `RabinGrid` (`0.573 ms`) and `ShamosHoey_DC` (`1.128 ms`) stay fast; N=100..1600 empirical slopes are `BruteForce m=2.02`, `ShamosHoey m=1.14`, `SweepLine m=1.06`, `RabinGrid m=1.01`.

## Benchmark Visualization (V2)

![Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis

- [TheAlgorithms/Python closest_pair_of_points.py](https://github.com/TheAlgorithms/Python/blob/master/divide_and_conquer/closest_pair_of_points.py) — Single divide-and-conquer script without Rabin randomized hashing, sweep-line comparison, or degenerate vertical-line stress tests.
- [Tosha1409/Closest_pair_of_points](https://github.com/Tosha1409/Closest_pair_of_points) — Basic textbook comparison lacking `math.hypot` underflow/overflow safety and empirical log-log scaling with IQR bands.
- [kennypanjaitan/Closest-Pair-of-Points](https://github.com/kennypanjaitan/Closest-Pair-of-Points) — Does not expose total primitive operations (sort + filter + distance) or Rabin grid rebuild overhead on lattice geometries.

## V2 Adversarial Review Remediations

Reviewed by: R1 (Methodology & Benchmark Fairness), R2 (Mathematical & Numerical Correctness), R3 (Visual & Statistical Verification).

- R1: Added total primitive operation accounting (`total_ops` = sort + filter + distance), added adversarial `Same_X_Degenerate` regime exposing `SweepLine_X` O(n^2) blowup (`83,258` ops / `4.83 ms`), removed per-node `set` allocation in Shamos-Hoey, and tracked Rabin grid `rebuilds`.
- R2: Added uniform `n < 2` and `math.isfinite` validation across all 4 solvers, switched to `math.hypot(dx, dy)` eliminating `1e-200` underflow and `1e200` overflow, and used origin-shifted `(x - x0) / delta` grid bucketing.
- R3: Unified scaling sweep to 8 seeds across N=100..1600 with correctness assertions, raw CSV logging, shaded IQR bands, `R^2` annotations, `O(N)`/`O(N^2)` reference guides, and explicit y-ticks in Panel B.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
