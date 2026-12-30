# Review & Remediation Log — P14 (bayes-naive-vs-logistic-vs-lda-qda-boundary-sim--g14t--p14)

- **Batch**: `20261230-g14t`
- **Review Coverage**: 1 independent reviewer (Interactive/Visual/AI/Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_library_sim`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 新增期望校准误差（ECE）指标与单类别训练集显式 `ValueError` 防护。
- 在 LDA/QDA 中引入基于 `pinv`/正则化的奇异协方差安全求逆，消除共线特征下的线性代数奇异矩阵崩溃。

## Post-Remediation Verification

全部 V2 分类器单测 PASS：验证异方差场景 QDA 显著优于线性边界（>=0.75）、相关特征下 LDA/Logistic 校准优于朴素贝叶斯、单类输入抛出 ValueError、奇异协方差无崩溃及 ECE 计算精准。
