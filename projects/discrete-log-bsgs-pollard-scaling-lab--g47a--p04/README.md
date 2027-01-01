# Discrete Logarithm (Brute Force vs BSGS vs Pollard Rho vs Pohlig-Hellman) Scaling Lab

- **Batch / Slot**: `20270101-g47a` / `P04`
- **Category**: `F` | **Exploration R&D**: `True` | **Real-Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R1 (c_c6beaa45f42c3826 Algorithm), R2 (c_5a3c5c115a5d329c Benchmark), R3 (c_95b0aaa5a461aff8 Visualization)

## Overview
Empirical cryptanalysis scaling lab comparing Brute Force, Baby-Step Giant-Step (BSGS), Pollard's Rho (Floyd cycle-finding), and pre-factored Pohlig-Hellman over safe prime subgroups vs 31-smooth order groups.

## Verified V2/V3 Highlights
- Safe prime subgroup (26-bit order q): BSGS (0.7003 ms) and Pohlig-Hellman (0.6970 ms) are 5.3x faster than Pollard Rho (3.7428 ms); at 18-bit order, Brute Force takes 2.6662 ms (64.1x slower than BSGS 0.0416 ms).
- 31-Smooth order group (26-bit order): Pre-factored Pohlig-Hellman collapses to 0.0393 ms — 20.5x faster than BSGS (0.8064 ms) and 187.5x faster than Pollard Rho (7.3697 ms).

## Benchmark Visualization
![Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis
- **[SymPy discrete_log](https://docs.sympy.org/latest/modules/ntheory.html#sympy.ntheory.residue_ntheory.discrete_log)** — Gap: Dispatches heuristically to BSGS/Rho/PH under one wrapper; does not plot comparative scaling curves across prime vs smooth subgroup orders.
- **[PARI/GP znlog](https://pari.math.u-bordeaux.fr/)** — Gap: Uses index calculus for large prime fields; lacks isolated pure-Python comparison of generic square-root algorithms vs Pohlig-Hellman.
- **[SageMath discrete_log](https://doc.sagemath.org/)** — Gap: Monolithic CAS environment rather than a lightweight reproducible benchmark with pre-factored order isolation.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
