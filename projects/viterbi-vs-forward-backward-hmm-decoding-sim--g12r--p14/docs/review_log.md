# Review & Remediation Log — P14 (viterbi-vs-forward-backward-hmm-decoding-sim--g12r--p14)

- **Batch**: `20261230-g12r`
- **Review Coverage**: 1 independent reviewer (Interactive/Visual/Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_library`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Added _validate_hmm validating shapes, finiteness, non-negativity, stochastic row sums == 1.0, and integer obs in [0, M) (blocking negative index wraparound).
- Added T>=2 / n_states>=1 / n_symbols>=1 guards and appended final post-update log-likelihood in baum_welch().

## Post-Remediation Verification

All V2 HMM tests PASS: exact Viterbi state recovery, normalized Forward-Backward posteriors, monotonically non-decreasing Baum-Welch log-likelihoods, and ValueError rejection on negative obs, unnormalized/negative probabilities, and T<2 EM sequences.
