# 缺失值插补（Mean / Median / kNN / MICE-Ridge）MCAR 与 MAR 偏态 12 种子实证研究

- **项目 ID**：`imputation-mean-median-knn-mice-lab--gem28c5--p11`
- **所属批次**：`20261230-gem-28c5`（槽位 `P11`）
- **类别**：`E` — 探索性多基线 12 种子科学实验研究
- **状态**：已完成（V3，独立评审数：3）
- **入口文件**：`experiment.py`

## 简介

探索性 12 种子（2801–2812）实证基准，在 MCAR 线性相关数据与 MAR 右偏重尾数据两种机制下系统对比 Mean、Median、kNN 与 MICE-Ridge 四种缺失值插补算法的 RMSE，诚实揭示 MICE 在偏态分布下的外推过拟合边界。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **复现图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 3 名独立只读评审员代码与方法学审计。
- **V3**：3 名独立评审 PASS/MINOR：确认零数据泄露与精确可复现性。MCAR 线性下 MICE_Ridge RMSE=0.4164 较 Mean (1.2738) 降 67.31%（H1 成立），kNN=0.8447 降 33.69%（H2 成立）；MAR 偏态下 MICE_Ridge=4.1963 劣于 Median=3.934（H3 否证），诚实结论：部分成立。

## 快速运行与复现

```bash
python3 experiment.py --self-test && python3 experiment.py
```

## 权威参照（≥ 3 个）

- [van Buuren, S. & Groothuis-Oudshoorn, K. (2011). mice: Multivariate Imputation by Chained Equations. JSS, 45(3).](https://doi.org/10.18637/jss.v045.i03)
- [Little, R. J. A. & Rubin, D. B. (2019). Statistical Analysis with Missing Data (3rd ed.). Wiley.](https://onlinelibrary.wiley.com/doi/book/10.1002/9781119482260)
- [scikit-learn User Guide — Imputation of missing values](https://scikit-learn.org/stable/modules/impute.html)
