# Modular Square Root (Tonelli-Shanks vs Cipolla vs Cantor-Zassenhaus) Scaling Lab

- **Batch / Slot**: `20270101-g47a` / `P02`
- **Category**: `F` | **Exploration R&D**: `True` | **Real-Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R1 (c_c6beaa45f42c3826 Algorithm), R2 (c_5a3c5c115a5d329c Benchmark), R3 (c_95b0aaa5a461aff8 Visualization)

## Overview
Pure-Python empirical study of modular square root algorithms over 64–256-bit primes, mapping the exact 2-adic valuation v2(p-1) crossover where Cipolla and Cantor-Zassenhaus overtake Tonelli-Shanks.

## Verified V2/V3 Highlights
- 256-bit p ≡ 3 mod 4 (v2=1, pure kernels validate=False): Tonelli-Shanks (93.79 us) and Fast p≡3 mod 4 (95.04 us) are ~6.9x faster than Cipolla (650.32 us) and 11.5x faster than Cantor-Zassenhaus (1076.70 us).
- High 2-adic valuation (256-bit, v2=48): Cipolla (618.68 us) already overtakes Tonelli-Shanks (865.75 us) and Cantor-Zassenhaus (909.39 us).
- 256-bit v2-sweep crossover: Tonelli-Shanks degrades quadratically in v2 from 94.99 us (v2=1) -> 870.54 us (v2=64) -> 2176.87 us (v2=128) -> 3605.55 us (v2=192), while Cipolla remains flat at 505.17 us (7.1x faster at v2=192).

## Benchmark Visualization
![Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis
- **[SymPy sqrt_mod](https://docs.sympy.org/latest/modules/ntheory.html)** — Gap: Uses Tonelli-Shanks by default without exposing side-by-side Cipolla or Cantor-Zassenhaus timing curves across extreme 2-adic valuations.
- **[FLINT (nmod_poly / fmpz_mod)](https://flintlib.org/)** — Gap: High-performance C library for polynomial factorization and modular arithmetic, not an educational scaling harness isolating v2(p-1) crossover thresholds.
- **[SageMath Mod.sqrt()](https://doc.sagemath.org/)** — Gap: Heavy mathematical suite wrapping PARI/FLINT; lacks lightweight standalone reproducible CSV/PNG crossover diagnostics.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
