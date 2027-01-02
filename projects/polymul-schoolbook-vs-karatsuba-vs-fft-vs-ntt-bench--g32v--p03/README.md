# Polynomial Multiplication Benchmark (Schoolbook vs Karatsuba vs Float64 FFT vs Exact NTT)

- **Batch / Slot**: `20261231-g32v` / `P03`
- **Category**: `F` (Exploration R&D)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `src/benchmark.py`

## Overview
Controlled 6-seed benchmark comparing Schoolbook O(n^2), Karatsuba O(n^1.585), iterative Cooley-Tukey Float64 FFT O(n log n), and exact Number Theoretic Transform (NTT mod 998244353) across degrees n=32..1024 and coefficient magnitudes 10^4..10^8.

## Core Mechanism
Pure-Python equalized implementations with direct cos/sin twiddles, strict NTT prime/primitive-root validation, empirical log-log scaling slopes, and a precision sweep crossing the IEEE-754 float64 2^53 mantissa cliff.

## V2 Verified Benchmark Highlights (`results/summary.json`)

| Degree n | Schoolbook (ms) | Karatsuba (ms) | FFT_float64 (ms) | NTT_998244353 (ms) |
| --- | --- | --- | --- | --- |
| 32 | 0.056 | 0.055 | 0.181 | 0.186 |
| 64 | 0.218 | 0.196 | 0.359 | 0.371 |
| 128 | 0.810 | 0.598 | 0.728 | 0.752 |
| 256 | 3.449 | 1.928 | 1.734 | 1.972 |
| 512 | 14.712 | 6.084 | 3.731 | 4.331 |
| 1024 | 62.839 | 18.262 | 8.009 | 9.470 |

**Precision Cliff (`n=256`, max absolute integer error):**
- Max coeff `10000`: FFT_float64 err=`0`, NTT/Karatsuba/Schoolbook err=`0`
- Max coeff `100000`: FFT_float64 err=`0`, NTT/Karatsuba/Schoolbook err=`0`
- Max coeff `1000000`: FFT_float64 err=`0`, NTT/Karatsuba/Schoolbook err=`0`
- Max coeff `10000000`: FFT_float64 err=`3`, NTT/Karatsuba/Schoolbook err=`0`
- Max coeff `50000000`: FFT_float64 err=`70`, NTT/Karatsuba/Schoolbook err=`0`
- Max coeff `100000000`: FFT_float64 err=`271`, NTT/Karatsuba/Schoolbook err=`0`

![V2 Benchmark Chart](assets/benchmark.png)
## Reference Projects & Gap Analysis
- https://github.com/fherma-ai/polymult_karatsuba
- https://github.com/wbeni95/complexity-pairs-dataset
- https://github.com/ZKNoxHQ/NTT

**Gap Analysis**: Most polynomial libraries benchmark either cryptographic NTT or float FFT in isolation without measuring the exact empirical crossover degree against Karatsuba or demonstrating float64 rounding failure past 2^53. This benchmark captures both crossover (FFT/NTT overtake Schoolbook around n=128 and reach 6.6x–7.8x speedup at n=1024) and exact vs float64 error divergence (max error 271 at 10^8 vs 0 for NTT).

## V2 Remediation Highlights
Extended coefficient magnitude sweep to 10^8 crossing float64 2^53 (exposing max absolute errors of 3, 70, and 271 for FFT vs 0 for NTT), added strict NTT modulus/root validation, switched to direct cos/sin twiddles, log2 x-axis in Panel B, and raised Panel D label headroom.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
