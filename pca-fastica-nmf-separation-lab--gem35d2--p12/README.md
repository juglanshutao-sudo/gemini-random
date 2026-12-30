# 有符号非高斯与稀疏非负混合下的盲源分离（PCA-SVD/FastICA/NMF-MU）探索实验室

- **项目编号**：`pca-fastica-nmf-separation-lab--gem35d2--p12`
- **批次与槽位**：`20261231-gem-35d2` / `P12`（类别 D：探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审份数**：3
- **官方实验结论**：`部分成立`

## 摘要

在 12 组固定种子（3501..3512）下评估源分离匹配相关系数 |r|：有符号非高斯混合中 FastICA（0.9978±0.0011）显著优于 PCA-SVD（0.8249±0.0735, t=8.1020, 12/12）与 NMF-MU（0.6838±0.1045, t=10.5049, 12/12）；稀疏非负混合中 NMF-MU（0.8644±0.0678）显著优于 PCA-SVD（0.7388±0.0676, t=3.9042, 10/12），但仍以 0/12 显著劣于 FastICA（0.9988±0.0007, t=-6.8578）。官方结论：部分成立。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：3 名独立评审员一致检出 MAJOR 结论过强问题：V1 判定规则忽略了 nmf_nmf_vs_fastica（FastICA 在非负场景 12/12 击败 NMF-MU），一致建议由「成立」降级为「部分成立」。
- **V3**：将 nmf_nmf_vs_fastica 纳入正式判定规则并诚实降级官方结论为「部分成立」，改为各算法独立子随机流，重跑 12 种子并视觉复核图表无误。

## 权威参照

- [Hyvärinen, A. & Oja, E. (2000) — Independent Component Analysis: Algorithms and Applications, Neural Networks](https://doi.org/10.1016/S0893-6080(00)00026-5)
- [Lee, D. D. & Seung, H. S. (1999) — Learning the parts of objects by non-negative matrix factorization, Nature](https://doi.org/10.1038/44565)
- [Jolliffe, I. T. (2002) — Principal Component Analysis, Springer](https://doi.org/10.1007/b98835)
