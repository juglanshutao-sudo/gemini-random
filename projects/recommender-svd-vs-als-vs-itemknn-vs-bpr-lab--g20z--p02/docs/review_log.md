# Review & Remediation Log — P02 (recommender-svd-vs-als-vs-itemknn-vs-bpr-lab--g20z--p02)

- **Batch**: `20261230-g20z`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Visual/Stats)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 新增 Steck 闭式 EASE^R 模型作为强线性基线，并与 10 种子配对 Wilcoxon 检验结合。
- 修复 ALS 冷启动零交互行/列清零、ItemKNN 负相似度截断与 k 边界钳制、BPR 预计算负样本池以及 eval_topk -inf 掩码与空测试集防护。
- 放大 Panel C 对数横轴右界至 14×max，彻底消除 206.27 ms 标签裁切，经 view_file 实图复验无遮挡。

## Post-Remediation Verification

10 种子单线程实测：稀疏均匀下 Implicit ALS（NDCG@10=0.420, Cov=0.860, 27.09 ms）与 EASE^R（0.402, Cov=0.825, 0.386 ms）领先，显著优于 Popularity（0.125, Wilcoxon p=0.00195）；稠密均匀下 Implicit ALS 达 0.593（Cov=0.990，对 EASE^R 0.574 亦显著 p=0.00195）；而在热门长尾偏斜下，闭式 EASE^R 以 NDCG@10=0.802（Recall=0.938, 0.385 ms）跃居第一，显著超越 ItemKNN（0.782）、BPR-SGD（0.767, 249.20 ms）、Popularity（0.761, p=0.00195）、Implicit ALS（0.732）与 PureSVD（0.479, p=0.00195）。
