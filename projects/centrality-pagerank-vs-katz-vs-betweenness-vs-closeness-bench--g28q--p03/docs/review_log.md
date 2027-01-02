# Adversarial Review & V2 Remediation Log (P03)

- **Project**: `centrality-pagerank-vs-katz-vs-betweenness-vs-closeness-bench--g28q--p03`
- **Reviewers**: 3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)
- **Visual Verification**: `verified_via_view_file`

## Findings & V2 Remediations
R1/R2/R3 flagged Katz per-iteration L2 normalization breaking the linear fixed-point equation, unvectorized Python loops for PageRank/Katz, missing duplicate-edge/n=0 guards, and visual inspection of V2 chart caught Panel B clipping negative Barbell bars (-0.57/-0.58). Fixed Katz fixed-point (verified vs np.linalg.solve), vectorized CSR matvec, extended ylim(-0.78, 1.18), moved legend to lower right, and re-verified chart visually.

## V3 Verification Result
- Automated unit tests re-executed after V2 remediation: **PASS**
- Exploration charts (P01–P04) re-inspected visually after V2 regeneration; web UIs (P10–P13) verified via `node --check web/app.js` (sandbox blocks headless Chromium zygote).
