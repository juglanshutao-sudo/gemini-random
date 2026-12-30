# 隐式反馈 Top-K 推荐算法对比实验室 (PureSVD vs EASE^R vs Implicit ALS vs ItemKNN vs BPR-SGD)

- **槽位 / 批次**: `P02` / `20261230-g20z`
- **分类**: `E` | **探索研发**: `是` | **真实需求**: `否`
- **入口**: `src/run_benchmark.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `passed_real_png_visual_inspection`）

## 简介

在稀疏均匀（6%）、稠密均匀（16%）与热门长尾偏斜（8%, skew=1.8）三类隐式交互矩阵（120×100, 10 种子）下，定量评估 PureSVD、闭式 EASE^R、Hu-Koren-Volinsky Implicit ALS、ItemKNN、BPR-SGD 与 Popularity 基线的 NDCG@10、Recall@10、目录覆盖率（Coverage@10）、单线程训练耗时与配对 Wilcoxon 显著性检验。

## 核心机制

新增 Steck (WWW 2019) 闭式线性自编码器 EASE^R 基线，修复冷启动用户/物品在 ALS 中的随机噪声残留，并为 BPR-SGD 预计算负样本池加速采样，全面记录 10 种子中位数与 P25–P75 IQR。

## V2–V3 实测结果与验收结论

10 种子单线程实测：稀疏均匀下 Implicit ALS（NDCG@10=0.420, Cov=0.860, 27.09 ms）与 EASE^R（0.402, Cov=0.825, 0.386 ms）领先，显著优于 Popularity（0.125, Wilcoxon p=0.00195）；稠密均匀下 Implicit ALS 达 0.593（Cov=0.990，对 EASE^R 0.574 亦显著 p=0.00195）；而在热门长尾偏斜下，闭式 EASE^R 以 NDCG@10=0.802（Recall=0.938, 0.385 ms）跃居第一，显著超越 ItemKNN（0.782）、BPR-SGD（0.767, 249.20 ms）、Popularity（0.761, p=0.00195）、Implicit ALS（0.732）与 PureSVD（0.479, p=0.00195）。

## V2 独立对抗评审整改摘要

- 新增 Steck 闭式 EASE^R 模型作为强线性基线，并与 10 种子配对 Wilcoxon 检验结合。
- 修复 ALS 冷启动零交互行/列清零、ItemKNN 负相似度截断与 k 边界钳制、BPR 预计算负样本池以及 eval_topk -inf 掩码与空测试集防护。
- 放大 Panel C 对数横轴右界至 14×max，彻底消除 206.27 ms 标签裁切，经 view_file 实图复验无遮挡。

## 参考项目与文献

- https://www.semanticscholar.org/paper/Collaborative-Filtering-for-Implicit-Feedback-Hu-Koren/184b7281a87ee16228b24716ca02b29519d52eb5
- https://arxiv.org/abs/1205.2618
- https://www.researchgate.net/publication/221141030_Performance_of_recommender_algorithms_on_top-N_recommendation_tasks
- https://files.grouplens.org/papers/www10_sarwar.pdf
