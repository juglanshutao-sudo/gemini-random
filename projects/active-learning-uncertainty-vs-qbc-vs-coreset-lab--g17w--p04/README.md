# 池式主动学习采样策略标注效率实验室 (Random vs Margin Uncertainty vs QBC vs Greedy k-Center Coreset)

- **批次 / 槽位**: `20261230-g17w` / `P04`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

在固定池（n_pool=400, n_test=300, 12 种子）与共享 RBF-Logistic 基学习器下，对比随机采样、边际不确定性（Margin Uncertainty）、集成委员会投票（QBC）与增量距离更新 Greedy k-Center Coreset 在同心圆环、15% 稀有正类不平衡池与四簇 XOR 上的真实梯形学习曲线 AUC、最终得分与单轮查询耗时。

## 核心机制

针对 15% 不平衡池改用 Balanced Accuracy 避免多数类精度幻觉；将 Coreset 距离更新优化为 O(b·|U|) 增量维护最小距离向量，统一 QBC 与单模型优化步数，并用真实梯形积分计算学习曲线 AUC。

## V2–V3 实测结果与验收结论

12 种子实测：Rare Cluster 15% Pos（Balanced Accuracy）下 Margin Uncertainty（梯形 AUC=0.864, 终值 0.872）与 QBC（AUC=0.808, 终值 0.832）大幅超越未加权全池上限（0.630），而 Random（0.615）与几何驱动的 Coreset（0.500）被多数类淹没；Concentric Rings（Accuracy）下 Margin Uncertainty 以 0.983 超越全池上限 0.980；单轮查询耗时 Random (0.04 ms) < Coreset (0.45 ms) < Margin (1.27 ms) < QBC (6.38 ms)。

## V2 独立对抗评审整改摘要

- 修复不平衡池精度失真：将 Rare Cluster 15% 改为 Balanced Accuracy 评估并叠加 0.50 平庸基线与全池上限。
- 修复 QBC 训练步数不公（统一 80 步）与单类采样崩溃，将 Coreset 从 O(b·|U|·|L|) 优化为增量 O(b·|U|) 并消除下标偏置打破平局。
- 将学习曲线 AUC 修正为真实梯形积分（np.trapz 归一化），动态收紧 Y 轴范围并保留两位小数耗时（0.04 ms/round），经 view_file 实图复验。

## 参考项目与文献

- https://burrsettles.com/pub/settles.activelearning.pdf
- https://www.researchgate.net/publication/221497539_Query_by_Committee
- https://arxiv.org/abs/1708.00489
- https://scikit-activeml.github.io/latest/generated/api/skactiveml.html
- https://modal-python.readthedocs.io/en/latest/
