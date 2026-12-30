# 主题模型对比实验室 (Collapsed Gibbs LDA vs KL-NMF vs Sign-Aligned TF-IDF LSA)

- **批次 / 槽位**: `20261230-g21a` / `P02`
- **分类**: `E` ｜ **探索研发**: `True` ｜ **真实需求**: `False`
- **入口**: `src/run_benchmark.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `passed_real_png_visual_inspection`

## 简介

在稀疏尖锐、中度混合与高重叠三类 Dirichlet 语料（130 训练 / 50 留出文档, 12 种子）下，使用非先知固定超参对比烧入平均后的折叠吉布斯 LDA、KL 散度 NMF 与符号对齐 TF-IDF LSA 的主题恢复余弦、留出集 NPMI 连贯性与耗时。

## 核心机制

修复 V1 单样本吉布斯方差过大（导致单测 0.74 < 0.80 失败）与 LSA SVD 符号任意性导致的整流失真，并在循环内增加 KL-NMF 零锁防护与留出集 NPMI 评估。

## V2 基准与测试结果

12 种子留出集评估（LDA 使用固定先验 α=0.25, β=0.12）：sparse_sharp 下 LDA（cos=0.998, NPMI=0.302, 2390.08 ms）与 KL-NMF（0.997, 0.302, 5.81 ms）持平而 NMF 快约 411×；moderate_mix 下两者均达 cos=0.992 / NPMI=0.172（NMF 5.84 ms vs LDA 2405.59 ms）；high_overlap 下 NMF（0.968）略优于 LDA（0.938）。符号对齐后 LSA 恢复率跃升至 0.769–0.846（1.54–2.08 ms）。

## V2 独立对抗评审整改摘要

- 消除 LDA 先知超参泄漏，增加 burn_in=25 后验采样平均与 searchsorted 采样。
- 修复 LSA SVD 符号翻转导致负权重主题被整流归零的缺陷。
- 改为 130/50 留出集 NPMI 评估与 12 种子 IQR 误差棒，Panel C 改为对数水平点图经 view_file 复验。

## 参考项目与文献

- https://www.jmlr.org/papers/volume3/blei03a/blei03a.pdf
- https://www.pnas.org/doi/10.1073/pnas.0307752101
- https://pubmed.ncbi.nlm.nih.gov/10548103/
- https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.NMF.html
- https://aclanthology.org/N10-1012/
- https://aclanthology.org/D11-1024/
- https://www.researchgate.net/publication/303802749_Indexing_by_Latent_Semantic_Analysis
