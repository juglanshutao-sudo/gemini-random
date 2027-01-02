# Review & Remediation Log — P04 (rl-qlearning-vs-doubleq-vs-sarsa-cliff-lab--g8m3--p04)

- **Batch**: `20261230-g8m3`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Replaced deterministic np.argmax in Double-Q with argmax_random and fixed 3.79x inflated CI by computing SE after per-seed smoothing.
- Added slip_prob=0.1 CliffWalk, greedy_eval_mean, and post-init peak Q(A,Left) over episodes 15..300.
- Raised Panel 2 ylim to (0, 100) with 95% CI shading (visually re-verified via view_file).

## Post-Remediation Verification

20 seeds CliffWalk: Q-Learning online0=-49.54, greedy0=-13.0, slip01=-36.70, falls=180.2; Double-Q online0=-41.51, greedy0=-80.8, slip01=-30.39, falls=138.3; SARSA online0=-22.93, greedy0=-33.8, slip01=-32.91, falls=84.2; Expected-SARSA online0=-21.82, greedy0=-15.0, slip01=-32.06, falls=79.0. MaxBias first100_left: Double-Q 14.0% (post_init_peak_Q=-0.002) vs Q-Learning 74.9% (0.093).
