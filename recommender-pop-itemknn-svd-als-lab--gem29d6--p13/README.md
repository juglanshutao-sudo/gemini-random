# 协同过滤矩阵补全（GlobalMean / ItemKNN / TruncSVD / ALS）稠密与冷启动 12 种子实证研究

- **项目 ID**：`recommender-pop-itemknn-svd-als-lab--gem29d6--p13`
- **所属批次**：`20261230-gem-29d6`（槽位 `P13`）
- **类别**：`E` — 探索性多基线 12 种子科学实验研究
- **状态**：已完成（V3，独立评审数：3）
- **入口文件**：`experiment.py`

## 简介

探索性 12 种子（2901–2912）协同过滤矩阵补全基准（严格训练/测试掩码隔离），在 45% 稠密观测与 14% 稀疏冷启动两种观测率下对比偏置均值、余弦 Item-kNN、截断 SVD 与正则化交替最小二乘（ALS）的测试集 RMSE 与耗时。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **复现图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 3 名独立只读评审员代码与方法学审计。
- **V3**：3 名独立评审 PASS/MINOR，V3 优化图表标签间距并复验。45% 稠密矩阵上 ALS RMSE 0.6499 较 GlobalMean (1.7729) 降 63.34% 且远胜 TruncSVD 1.3252（H1 成立）；14% 稀疏冷启动下 ALS 过拟合至 2.0654 劣于 ItemKNN 1.9009（H2 否证）；ALS 耗时 17.632ms 慢于 GlobalMean 0.554ms（H3 否证），诚实结论：部分成立。

## 快速运行与复现

```bash
python3 experiment.py --self-test && python3 experiment.py
```

## 权威参照（≥ 3 个）

- [Koren, Y., Bell, R., & Volinsky, C. (2009). Matrix Factorization Techniques for Recommender Systems. IEEE Computer, 42(8).](https://doi.org/10.1109/MC.2009.263)
- [Zhou, Y. et al. (2008). Large-Scale Parallel Collaborative Filtering for the Netflix Prize. AAIM 2008.](https://doi.org/10.1007/978-3-540-68880-8_32)
- [Sarwar, B. et al. (2001). Item-Based Collaborative Filtering Recommendation Algorithms. WWW 2001.](https://doi.org/10.1145/371920.372071)
