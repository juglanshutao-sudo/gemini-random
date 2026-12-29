# Microservice Cascading Failure & Circuit Breaker Policies under Brownout Lab

- **Project ID**: `circuit-breaker-cascade-lab--gem2a4c--p15`
- **Batch**: `20261230-gem-2a4c` (`P15`, Category `E`)
- **Entrypoint**: `cb_lab.py`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `3`

## Summary
12-seed discrete-event microservice simulation comparing No_Breaker, Consec_Breaker, Sliding_Breaker, and latency-driven Adaptive_Limit under 60-tick downstream brownout with CRN arrival-cohort accounting.

## Official Scientific Verdict
**`有条件成立`** (3 independent reviewers audited code, fairness, and `results.json`; visual chart verified in `benchmark_plot.png`).

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: All 3 Independent Reviewers (A, B, C) flagged CRITICAL metric contamination (0.2-tick fast-fails mixed into P95), completion-vs-arrival tick healthy-cohort mismatch, stale HALF_OPEN probe hijacking, and error-driven Adaptive_Limit collapse.
- **V3**: Separated served-request P95 from overall P95, tagged arrival ticks with full drain, tracked explicit is_probe in HALF_OPEN, switched Adaptive_Limit to latency-based AIMD, added Sliding_Breaker pool-overflow trip, and fixed chart label overlap. Re-ran 12 seeds: breakers cut served P95 63.33% (15.0->5.5) and keep 88.08% healthy goodput, while Adaptive_Limit dominates (1.0 P95, 89.91% goodput). Verdict: 有条件成立.

## Authoritative References
- [Nygard (2018) Release It! Design and Deploy Production-Ready Software (2nd Ed.)](https://pragprog.com/titles/mnee2/release-it-second-edition/)
- [Google SRE Book — Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/)
- [Netflix TechBlog — Performance Under Load (Adaptive Concurrency Limits)](https://netflixtechblog.medium.com/performance-under-load-3e6fa9a60581)
