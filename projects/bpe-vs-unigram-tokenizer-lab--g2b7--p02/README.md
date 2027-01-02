# Pure-Python BPE vs Unigram LM (EM + Viterbi) Subword Tokenizer Lab

- **Batch / Slot**: `20261230-g2b7` / `P02`
- **Category**: `E` | **Exploration**: `True` | **Real-Demand**: `False`
- **Stage**: `V3` (Reviewed & Verified)
- **References**: google/sentencepiece, huggingface/tokenizers, karpathy/minbpe

## V2–V3 Review Fixes
Fixed lossless multi-space pre-tokenizer, base-char pruning guard, disjoint 75/25 train-test split, true leave-one-out Viterbi pruning loss & logsumexp renormalization.
