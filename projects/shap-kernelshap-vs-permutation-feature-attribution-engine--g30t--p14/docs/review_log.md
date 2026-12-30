# Adversarial Review & V2 Remediation Log — P14 (`shap-kernelshap-vs-permutation-feature-attribution-engine--g30t--p14`)

- **Batch**: `20261231-g30t`
- **Reviewers**: 1 independent systems & interactive QA reviewer (R5)
- **Final Verification**: All automated `unittest` checks passing (`V3`).

## Reviewer Findings & V2 Remediations

### R5 (Systems & Interactive QA)
- Flagged `m==1` / `n_samples<2` crashes and double-weighted importance sampling bias in KernelSHAP.
- **V2 Fix**: Added clean early return for `m==1`, enforced minimum coalition budget, and fixed KernelSHAP sampling weights so unbiasedness holds against Exact Shapley.
