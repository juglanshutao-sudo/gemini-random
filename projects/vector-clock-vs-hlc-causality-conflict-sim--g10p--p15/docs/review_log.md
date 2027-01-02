# Review & Remediation Log — P15 (vector-clock-vs-hlc-causality-conflict-sim--g10p--p15)

- **Batch**: `20261230-g10p`
- **Review Coverage**: 1 independent reviewer (Interactive/AI/Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Fixed hlc_max_drift_from_pt to measure against true per-event physical time (23ms) rather than global max.
- Raised ValueError on mismatched VectorClock lengths and generalized simulation to arbitrary n_nodes >= 2.

## Post-Remediation Verification

Across 21 true concurrent event pairs: Vector Clock recall=1.000 (0 false orders), Lamport incurs 14 false-order pairs, and HLC max drift from true per-event physical time is bounded at 23ms. All tests pass.
