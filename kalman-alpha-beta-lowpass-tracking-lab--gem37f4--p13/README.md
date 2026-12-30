# 一维机动目标滤波跟踪（Kalman-CV / Alpha-Beta / EMA / Raw）12 种子对照实验室

- **项目 ID**：`kalman-alpha-beta-lowpass-tracking-lab--gem37f4--p13`
- **所属批次**：`20261231-gem-37f4`（槽位 `P13`，类别 `D` — 探索研发与对照基准实验室）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立只读评审员

## 项目简介
在 12 种子含确定性正弦机动加速度 0.6·sin(0.06k) 与高测量噪声（σ_z=1.5）的一维目标跟踪任务中，Kalman-CV（RMSE 0.7897）显著优于 EMA（1.0604, t=-5.645）和原始观测（1.4915），但因稳态增益收敛偏低（α≈0.082）产生相位滞后，显著落后于高响应固定增益 Alpha-Beta（0.6923, t=+2.435）。官方结论：有条件成立。

## 探索实验结论
- **官方结论标签**：`有条件成立`
- **独立评审人次**：3 名独立只读评审员
- **实验产物**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 3 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：3 名独立评审确认滤波器方程与统计无误，并深入揭示 Kalman-CV 在正弦机动失配下稳态增益仅 α=0.0821 导致落后于 Alpha-Beta(0.28, 0.04) 的物理机理；V3 将稳态滞后根因完整写入技术说明，维持有条件成立结论。

## 权威参照
- [Kalman, R. E. (1960) — A New Approach to Linear Filtering and Prediction Problems](https://asmedigitalcollection.asme.org/fluidsengineering/article/82/1/35/397706)
- [Kalata, P. R. (1984) — The Tracking Index: A Generalized Parameter for α-β and α-β-γ Target Trackers, IEEE TAES](https://ieeexplore.ieee.org/document/4103978)
- [Bar-Shalom, Y., Li, X. R. & Kirubarajan, T. (2001) — Estimation with Applications to Tracking and Navigation](https://onlinelibrary.wiley.com/doi/book/10.1002/0471221279)
