# K-Medoids 标准 PAM (BUILD+SWAP) vs K-Means++、GMM-EM 与 K-Medians 抗离群探索实验

- **批次 / 槽位**：`20261231-gem-50v2` / `P15`
- **类别**：D · 探索研发与多基线统计基准实验
- **状态**：已完成（V3）
- **独立评审数**：3
- **官方结论标签**：`部分成立`
- **入口文件**：`experiment.py`

## 简介
对比真正 Kaufman-Rousseeuw PAM（BUILD + 全局 SWAP）、K-Means++、GMM-EM 与 K-Medians 在 10% 极端离群点、干净高斯与重尾拉普拉斯 3 工况 × 12 种子上的中心恢复 RMSE。官方结论：部分成立（R1 极端离群下 PAM 1.55 压倒性击败 K-Means++ 21.06, t=-18.006，但未显著胜过均匀初始化的 GMM-EM 2.72 或 K-Medians 0.19；R2 干净高斯下 K-Means++ 0.121 胜出）。

## V3 独立评审修复与复验
修复三位独立评审共同指出的 [HIGH] 重大缺陷：将 Alternate-KMedoids 重写为标准 PAM BUILD+SWAP（R1 误差直降 12.4×，从 19.10 降至 1.55），并为 K-Medians/GMM-EM 改用均匀随机初始化消除 D² 离群点劫持。

## 权威参照
- [Kaufman & Rousseeuw (1990) — Finding Groups in Data: An Introduction to Cluster Analysis (PAM)](https://doi.org/10.1002/9780470316801)
- [Arthur & Vassilvitskii (2007) — k-means++: The Advantages of Careful Seeding, SODA](https://dl.acm.org/doi/10.5555/1283383.1283494)
- [Schubert & Rousseeuw (2019) — Faster k-Medoids Clustering: Improving the PAM, CLARA, and CLARANS Algorithms](https://doi.org/10.1007/978-3-030-32047-8_16)
