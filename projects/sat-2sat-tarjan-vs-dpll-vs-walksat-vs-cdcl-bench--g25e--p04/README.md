# Boolean SAT Solver Benchmark: Tarjan 2-SAT vs DPLL vs VSIDS-CDCL (1-UIP) vs WalkSAT

> Batch `20261231-g25e` · Slot `P04` · Domain `G` · Category `exploration` · Stage `V3`

## Overview
Multi-regime SAT solver benchmark comparing linear-time Tarjan SCC 2-SAT, chronological DPLL, 1-UIP CDCL with VSIDS activity heuristics, and occurrence-indexed WalkSAT across Random 2-SAT, Phase-Transition 3-SAT, and Structured Dead-End UNSAT instances.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
python3 src/benchmark.py  # regenerates data/metrics.json & assets/benchmark.png
```

## Benchmark Visualization
![Benchmark Chart](assets/benchmark.png)

## V2 Adversarial Review Highlights

- Replaced boolean returns with explicit SAT / UNSAT / UNKNOWN status codes so budget exhaustion is never conflated with proven UNSAT.
- Upgraded CDCL with VSIDS activity bump/decay and added a Structured Dead-End UNSAT regime where CDCL beats DPLL by 15.5x runtime (0.16ms vs 2.48ms) and 48.8x fewer decisions (9 vs 439).
- Separated WalkSAT SAT-only runtime from UNSAT cutoff hits, optimized WalkSAT break-count via variable occurrence lists, added IQR error bars, and fixed clipped bar annotations & duplicate n= labels.

## Authoritative References

- [Aspvall, Plass & Tarjan (1979), A Linear-Time Algorithm for Testing the Truth of Certain Quantified Boolean Formulas](https://doi.org/10.1016/0020-0190(79)90002-4)
- [Davis, Logemann & Loveland (1962), A Machine Program for Theorem-Proving (CACM)](http://dx.doi.org/10.1145/368273.368557)
- [Selman, Kautz & Cohen (AAAI 1994), Noise Strategies for Improving Local Search](https://aaai.org/papers/00337-AAAI94-051-noise-strategies-for-improving-local-search/)
- [Marques-Silva & Sakallah (IEEE TC 1999), GRASP: A Search Algorithm for Propositional Satisfiability](https://www.computer.org/csdl/journal/tc/1999/05/t0506/13rRUxCRFVx)
