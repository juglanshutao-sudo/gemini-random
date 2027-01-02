# Control Variates MC vs Crude, Antithetic & Stratified 12 种子方差缩减实验

- **项目 ID**：`control-variates-vs-crude-antithetic-stratified-mc-lab--gem107e4--p13`
- **批次 / 槽位**：`20270102-gem-107e4` / `P13`
- **类别**：`D`（探索研发与对照实验）
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成，独立评审数：3）

## 项目简介

12 种子（N=512, 15 重复/种子）蒙特卡洛方差缩减对照实验：CV-MC 在 4D 亚式篮子期权上以几何平均解析解为控制变量，RMSE 降至 0.0025（较 Crude 0.0079 降低 69.1%, t=-14.66，且显著优于 Antithetic 与 4⁴ 分层采样），但在正交控制变量反例 cos(2πx)（ρ=0）下退化至与 Crude 相当（0.0334 vs 0.0332），且 Task B 降幅 69.1% 略低于 70% 预设阈值；官方结论：部分成立。

## 探索实验官方结论与复现

- **官方结论标签**：`部分成立`
- **独立评审人数**：3 名独立只读子智能体（Reviewer-A / Reviewer-B / Reviewer-C）
- **复现命令**：`python3 experiment.py`（12 种子 `df=11, t_crit=2.201`，结果保存于 `results.json` 与 `benchmark_plot.png`）

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 3 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-A/B/C 三方修复：将 Task B 真值参考提升至 40 万对对偶样本（80 万次求值，SE=1.36e-4）并记录于 results.json、增加 `N % 256 == 0` 断言与 `taskB_cv_vs_strat` 配对检验、将图表 Panel 1 & 3 改为对数坐标清晰呈现 Stratified 极小柱高；12 种子全量复验并视觉验收图表。

## 权威参照（References）

- [Glasserman (2003): Monte Carlo Methods in Financial Engineering — Chapter 4 (Control Variates)](https://doi.org/10.1007/978-0-387-21617-1)
- [Kemna & Vorst (1990): A pricing method for options based on average asset values (JBF)](https://doi.org/10.1016/0378-4266(90)90039-5)
- [Owen (2013): Monte Carlo theory, methods and examples — Chapter 8](https://artowen.su.domains/mc/)
