# Independent Adversarial Review & V2 Remediation Log — P04 (Boolean SAT Solver Benchmark: Tarjan 2-SAT vs DPLL vs VSIDS-CDCL (1-UIP) vs WalkSAT)

- **Batch**: `20261231-g25e`
- **Stage**: `V3` (Post-remediation verified)
- **Independent Reviewers**: R1 (Fairness & Methodology), R2 (Math & Correctness), R3 (Visual & Stats)

## V2 Remediations Applied & Verified

- Replaced boolean returns with explicit SAT / UNSAT / UNKNOWN status codes so budget exhaustion is never conflated with proven UNSAT.
- Upgraded CDCL with VSIDS activity bump/decay and added a Structured Dead-End UNSAT regime where CDCL beats DPLL by 15.5x runtime (0.16ms vs 2.48ms) and 48.8x fewer decisions (9 vs 439).
- Separated WalkSAT SAT-only runtime from UNSAT cutoff hits, optimized WalkSAT break-count via variable occurrence lists, added IQR error bars, and fixed clipped bar annotations & duplicate n= labels.

## Final Verification
- `python3 -m unittest discover -s tests`: **PASS**
- `assets/benchmark.png`: Visually inspected in V1 and re-verified after V2 fixes via `view_file` (**PASS**).
