# Review & Remediation Log — P04 (active-learning-uncertainty-vs-qbc-vs-coreset-lab--g17w--p04)

- **Batch**: `20261230-g17w`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复不平衡池精度失真：将 Rare Cluster 15% 改为 Balanced Accuracy 评估并叠加 0.50 平庸基线与全池上限。
- 修复 QBC 训练步数不公（统一 80 步）与单类采样崩溃，将 Coreset 从 O(b·|U|·|L|) 优化为增量 O(b·|U|) 并消除下标偏置打破平局。
- 将学习曲线 AUC 修正为真实梯形积分（np.trapz 归一化），动态收紧 Y 轴范围并保留两位小数耗时（0.04 ms/round），经 view_file 实图复验。

## Post-Remediation Verification

12 种子实测：Rare Cluster 15% Pos（Balanced Accuracy）下 Margin Uncertainty（梯形 AUC=0.864, 终值 0.872）与 QBC（AUC=0.808, 终值 0.832）大幅超越未加权全池上限（0.630），而 Random（0.615）与几何驱动的 Coreset（0.500）被多数类淹没；Concentric Rings（Accuracy）下 Margin Uncertainty 以 0.983 超越全池上限 0.980；单轮查询耗时 Random (0.04 ms) < Coreset (0.45 ms) < Margin (1.27 ms) < QBC (6.38 ms)。
