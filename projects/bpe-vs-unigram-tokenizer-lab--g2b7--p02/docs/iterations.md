# V0–V3 Iteration Log — P02

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (google/sentencepiece, huggingface/tokenizers, karpathy/minbpe).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (3 independent reviewers (Problem/Fairness, Math/Code, Stats/Counterexamples)) and remediated all high/medium findings: Fixed lossless multi-space pre-tokenizer, base-char pruning guard, disjoint 75/25 train-test split, true leave-one-out Viterbi pruning loss & logsumexp renormalization.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`verified_via_view_file`).
