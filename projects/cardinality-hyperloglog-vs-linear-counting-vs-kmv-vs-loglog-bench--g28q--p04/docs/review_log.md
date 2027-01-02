# Adversarial Review & V2 Remediation Log (P04)

- **Project**: `cardinality-hyperloglog-vs-linear-counting-vs-kmv-vs-loglog-bench--g28q--p04`
- **Reviewers**: 3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)
- **Visual Verification**: `verified_via_view_file`

## Findings & V2 Remediations
R1/R2/R3 flagged KMV zero-variance bug caused by additive seed shift in SplitMix64, missing small-range correction in LogLog, N capped at 20k hiding LinearCounting saturation, and Panel A legend overlap. V2 fixed seed mixing via multiplicative XOR, added LogLog+LC and exact alpha_m, extended N to 160k over 15 seeds, moved legend to lower right, and visually verified Panel B per-element latency.

## V3 Verification Result
- Automated unit tests re-executed after V2 remediation: **PASS**
- Exploration charts (P01–P04) re-inspected visually after V2 regeneration; web UIs (P10–P13) verified via `node --check web/app.js` (sandbox blocks headless Chromium zygote).
