# HMM Decoding Lab: Log-Space Viterbi vs Forward-Backward & Baum-Welch EM

- **批次 / 槽位**: `20261230-g12r` / `P14`
- **类别 / 标签**: `E` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/hmm_lab.py`
- **独立评审**: 1 独立评审 (Interactive/Visual/Systems)
- **视觉复验**: `not_applicable_library`

## 项目简介

Pure-NumPy Hidden Markov Model lab implementing log-space Viterbi MAP decoding, Forward-Backward posterior marginals, and Baum-Welch EM parameter learning with strict stochastic-matrix and observation-index validation.

## 核心机制

Log-domain logsumexp Viterbi and Forward-Backward preventing underflow on long sequences, strict _validate_hmm enforcing non-negative finite stochastic rows summing to 1.0 and integer obs in [0, M), and Baum-Welch monotonic log-likelihood tracking including final post-update LL.

## V2–V3 实测结果与验收结论

All V2 HMM tests PASS: exact Viterbi state recovery, normalized Forward-Backward posteriors, monotonically non-decreasing Baum-Welch log-likelihoods, and ValueError rejection on negative obs, unnormalized/negative probabilities, and T<2 EM sequences.

## V2 独立对抗评审整改摘要

- Added _validate_hmm validating shapes, finiteness, non-negativity, stochastic row sums == 1.0, and integer obs in [0, M) (blocking negative index wraparound).
- Added T>=2 / n_states>=1 / n_symbols>=1 guards and appended final post-update log-likelihood in baum_welch().

## 参考项目与文献

- https://www.cs.ubc.ca/~murphyk/Bayes/rabiner.pdf
- https://cris.technion.ac.il/en/publications/error-bounds-for-convolutional-codes-and-an-asymptotically-optimu
- https://github.com/hmmlearn/hmmlearn
- https://hmmlearn.readthedocs.io/
