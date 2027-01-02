# Independent Adversarial Review — P02 (`bpe-vs-unigram-tokenizer-lab--g2b7--p02`)

- **Reviewers**: 3 independent reviewers (Problem/Fairness, Math/Code, Stats/Counterexamples)
- **Key Findings & V2–V3 Fixes**: Fixed lossless multi-space pre-tokenizer, base-char pruning guard, disjoint 75/25 train-test split, true leave-one-out Viterbi pruning loss & logsumexp renormalization.
- **Re-Verification**: All automated tests PASS after V2–V3 remediation.
