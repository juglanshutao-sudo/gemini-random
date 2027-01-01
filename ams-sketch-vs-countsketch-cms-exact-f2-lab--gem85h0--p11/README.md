# 探索研发：AMS Tug-of-War Sketch vs Count-Sketch / CMS / Exact F2 矩估计基准

- **项目编号**：`P11` / `ams-sketch-vs-countsketch-cms-exact-f2-lab--gem85h0--p11`
- **所属批次**：`20270101-gem-85h0`（独立工作分支 `batch/20270101-gem-85h0`）
- **类别**：`D`（探索研发）
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方实验结论**：`部分成立`

## 简介

在固定 160 计数器预算与 12 独立随机种子下，对照 AMS Tug-of-War、Count-Sketch(F2)、Count-Min Sketch(F2) 与 Exact-F2 在中等偏斜（Zipf α=0.6）与重尾（Zipf α=1.2）数据流上的二阶矩相对误差。实测 AMS 在 α=0.6 显著优于 CS（12.8% vs 25.8%, t=-3.54）与 CMS（1043.4%, t=-68.91），但在 α=1.2 略逊于 CS（6.9% vs 4.2%, t=+1.38, 不显著），官方结论：部分成立。

## 迭代与复验记录（V0–V3）

- **V0**：完成立项登记、历史零重叠查重与最小原型骨架。
- **V1**：实现完整功能并执行自动化自测 / 12 种子可复现实验。
- **V2**：完成 3 名独立评审审查并定位边界缺陷。
- **V3**：经 3 名独立评审（Reviewer-A/B/C）交叉复核：t 检验零误差复现；V3 采纳建议在 elif 判定补充 ttest_ams_vs_cms['sig'] 检验，并将左子图改用对数坐标轴使 AMS(12.8%) 与 CS(25.8%) 柱形清晰可读，视觉复检 PASS。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## 权威参照

- [Alon, Matias & Szegedy (1999) — The Space Complexity of Approximating the Frequency Moments (JCSS)](https://doi.org/10.1006/jcss.1997.1545)
- [Charikar, Chen & Farach-Colton (2004) — Finding Frequent Items in Data Streams (Count-Sketch)](https://doi.org/10.1016/j.tcs.2003.09.013)
- [Cormode & Muthukrishnan (2005) — An Improved Data Stream Summary: The Count-Min Sketch](https://doi.org/10.1016/j.jalgor.2003.12.001)
