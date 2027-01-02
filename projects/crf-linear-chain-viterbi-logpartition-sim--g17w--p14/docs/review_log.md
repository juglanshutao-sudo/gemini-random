# Review & Remediation Log — P14 (crf-linear-chain-viterbi-logpartition-sim--g17w--p14)

- **Batch**: `20261230-g17w`
- **Review Coverage**: 1 independent adversarial reviewer (Interactive/Systems QA)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli_tool`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复空序列 L=0 索引崩溃与全 -inf 输入导致 logsumexp 产生 NaN 的数值缺陷。
- 修复 fit() 中 L2 正则项未按 batch 大小一致缩放的梯度偏差问题。

## Post-Remediation Verification

全部单元测试 PASS（涵盖 L=0 空序列保护、全 -inf 掩码转移零 NaN、前向/后向 log Z(x) 严格一致、精确边际概率与有限差分梯度对拍）。
