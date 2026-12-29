# Independent Adversarial Review Record — P14 (`speculative-decoding-acceptance-sim--g5e3--p14`)

- **Reviewers**: 1 independent reviewer (Interactive/AI/Systems)
- **Review Pass**: Wave-2 Independent Adversarial Audit (post-V1, pre-V2)
- **Final V2/V3 Verification**: `python3 -m unittest discover -s tests -v` -> **PASS** (`visual_verification: not_applicable_cli`)

## Findings Raised & V2 Remediation Applied

- Added strict _validate_probs(p, q) checking non-negativity, finite values, matching vocabulary lengths, and unit sum.
- Added closed-form theoretical_speedup(beta, gamma, cost_ratio) and verified empirical match in results/metrics.json.

## Residual Environment Limitations

- Remote GitHub push is pending local credentialed push (`completed_local_pending_remote_push`).
- All generated figures/outputs were verified directly in the sandbox.
