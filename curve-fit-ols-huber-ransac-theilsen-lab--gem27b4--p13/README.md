# 探索实验室：稳健线性回归对比（OLS vs Huber IRLS vs Theil-Sen vs RANSAC）

- **项目 ID**：`curve-fit-ols-huber-ransac-theilsen-lab--gem27b4--p13`
- **所属批次**：`20261230-gem-27b4`（槽位 `P13`）
- **类别**：`E` — 探索性多基线多种子对比实验研发
- **当前阶段**：`V3`（已完成，独立评审数：3）
- **入口文件**：`experiment.py`

## 简介

跨 12 随机种子（N=120）在纯净高斯噪声与 25% 高杠杆 X 异常值（Bad Leverage Points）下对比 OLS、Huber IRLS、Theil-Sen 与 RANSAC 的斜率 MAE：高杠杆污染下 RANSAC（降误差 99.78%，MAE=0.0100）与 Theil-Sen（降 93.68%，MAE=0.2811）大幅胜出 OLS（4.4473，H2 成立），而 Huber M-估计如理论预测在高杠杆点处崩溃（MAE=4.4698，H3 证伪），纯净高斯下 12 种子均值 RANSAC 0.00766 略低于 OLS 0.00830（H1 未达标），诚实结论「部分成立」。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **实验数据与图表**：见同目录 `results.json` 与 `benchmark_plot.png`（已执行视觉核查，12 随机种子 `2701..2712` 可完全复现）。

## 复现与验证

```bash
python3 experiment.py --self-test && python3 experiment.py
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 3 名独立只读子智能体代码与方法学审计。
- **V3**：3 名独立评审一致 PASS：OLS、Huber IRLS、Theil-Sen 与 RANSAC 数学实现无误，真实呈现了 M-估计在高杠杆 X 异常值下的 0% 崩溃点现象，结论「部分成立」客观诚实。

## 权威参照（≥ 3 项）

- [Huber, P. J. (1964). Robust Estimation of a Location Parameter. Annals of Mathematical Statistics](https://doi.org/10.1214/aoms/1177703732)
- [Fischler, M. A. & Bolles, R. C. (1981). Random Sample Consensus (RANSAC). Communications of the ACM](https://doi.org/10.1145/358669.358692)
- [Theil-Sen estimator — Wikipedia](https://en.wikipedia.org/wiki/Theil%E2%80%93Sen_estimator)
