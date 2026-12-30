# Neumaier 改进补偿求和 vs Kahan、两两求和与朴素求和（float32）探索实验

- **项目编号**：`kahan-neumaier-compensated-sum-lab--gem44p5--p13`（Batch `20261231-gem-44p5` / `P13`）
- **分类**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在 IEEE-754 单精度 float32（长度 4096）下，对比 Neumaier 补偿求和、经典 Kahan 求和、两两（Pairwise）求和与朴素求和在跨量级灾难抵消与均匀正数两类序列上的 12 种子相对误差。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`（`CONDITIONALLY SUPPORTED`）
- **统计依据**：In IEEE-754 float32 over 4096 elements, Neumaier compensated summation wins 3/3 baselines on mixed-magnitude cancellation (vs Kahan t=-33.5189, vs Pairwise t=-37.0186) and 1/3 on uniform positive sums.
- **产物文件**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 3 份独立子智能体严格评审。
- **V3**：V3 按 3 名独立评审意见修正 1e7→1e8 过期注释并在 results.json 中补充两两求和（Pairwise）对抵消对间距/顺序敏感的说明；跨量级抵消区间 3/3 显著胜出（-7.00 vs Kahan -1.55, t=-33.52），均匀正数区间与 Kahan 打平（-7.80），0/12 截断，结论为「有条件成立」。

## 权威参考（≥3）

- [A. Neumaier, Rundungsfehleranalyse einiger Verfahren zur Summation endlicher Summen (ZAMM, 1974)](https://onlinelibrary.wiley.com/doi/10.1002/zamm.19740540106)
- [W. Kahan, Pracniques: Further Remarks on Reducing Truncation Errors (CACM, 1965)](https://dl.acm.org/doi/10.1145/363707.363723)
- [N. J. Higham, Accuracy and Stability of Numerical Algorithms (SIAM, 2nd ed., 2002)](https://epubs.siam.org/doi/book/10.1137/1.9780898718027)
