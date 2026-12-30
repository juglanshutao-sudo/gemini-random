# 杠杆异常值污染协方差估计（Fast-MCD/Huber-M/Tyler-M/Sample-Cov）12 种子对照实验室

- **项目 ID**：`mcd-huber-tyler-sample-cov-est-lab--gem38g5--p13`
- **所属批次**：`20261231-gem-38g5`（槽位 `P13`，类别 `D` — 探索研发与对照基准实验室）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立只读评审员

## 项目简介
在 12 种子 8 维 15% 偏移杠杆异常簇污染下对比 4 种协方差估计器（均经 Wilson-Hilferty χ² 中位数一致性校准）。Fast-MCD 相对 Frobenius 误差仅 0.2801，显著优于 Huber-M（0.4535, t=-7.697）、Tyler-M（0.5186, t=-7.986）与崩溃的样本协方差（6.6944, t=-47.573）。官方结论：成立。

## 探索实验结论
- **官方结论标签**：`成立`
- **独立评审人次**：3 名独立只读评审员
- **实验产物**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 3 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：3 名独立评审全票 PASS：证实 Wilson-Hilferty χ² 中位数校准误差 <0.1%，且 Fast-MCD 在非对称偏移异常簇下显著超越固定位置中位数的 Tyler-M 与 Huber-M。

## 权威参照
- [Rousseeuw, P. J. & Van Driessen, K. (1999) — A Fast Algorithm for the Minimum Covariance Determinant Estimator, Technometrics](https://www.tandfonline.com/doi/abs/10.1080/00401706.1999.10485670)
- [Tyler, D. E. (1987) — A Distribution-Free M-Estimator of Multivariate Scatter, Annals of Statistics](https://projecteuclid.org/journals/annals-of-statistics/volume-15/issue-1/A-Distribution-Free-M-Estimator-of-Multivariate-Scatter/10.1214/aos/1176350263.full)
- [Maronna, R. A. et al. (2019) — Robust Statistics: Theory and Methods (2nd Ed.)](https://onlinelibrary.wiley.com/doi/book/10.1002/9781119214656)
