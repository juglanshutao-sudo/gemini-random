# Independent Adversarial Review Record — P01 (`sketch-cms-vs-hll-vs-tdigest-stream-lab--g5e3--p01`)

- **Reviewers**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Review Pass**: Wave-2 Independent Adversarial Audit (post-V1, pre-V2)
- **Final V2/V3 Verification**: `python3 -m unittest discover -s tests -v` -> **PASS** (`visual_verification: verified_via_view_file`)

## Findings Raised & V2 Remediation Applied

- Budgeted TDigest staging buffer inside the declared memory_kb cap so equal-byte comparison against Reservoir Sampling is strictly fair.
- Added bounded SpaceSaving heap compaction (<=2*capacity) and count==0 no-op guard to prevent unbounded stale heap growth.
- Added min_val/max_val tail interpolation and finite-value guard in TDigest.
- Expanded all three tasks to 5 seeds with mean ± 1 SD reporting, clamped exact-0 log-scale floor (1e-4) in plots, and overlaid theoretical HLL 1.04/sqrt(m) curve.

## Residual Environment Limitations

- Remote GitHub push is pending local credentialed push (`completed_local_pending_remote_push`).
- All generated figures/outputs were verified directly in the sandbox.
