# 一维阶跃边缘信号去噪（TV-Chambolle/中值/Savitzky-Golay/高斯）12 种子对照实验室

- **项目 ID**：`tv-chambolle-savgol-gaussian-denoise-lab--gem38g5--p15`
- **所属批次**：`20261231-gem-38g5`（槽位 `P15`，类别 `D` — 探索研发与对照基准实验室）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立只读评审员

## 项目简介
在 12 种子含 5 处陡峭阶跃边缘的 1D 分段常数信号（σ=0.45）上对比 4 种滤波器。Chambolle 对偶投影全变分去噪在全局 RMSE（0.1330 vs Median-7 0.2301 t=-27.084, vs Savitzky-Golay 0.3309 t=-50.557, vs Gaussian 0.3225 t=-61.360）与阶跃边缘区 RMSE（0.2767 vs Median-7 0.3877 t=-10.794, vs SavGol 0.8524 t=-36.904, vs Gaussian 0.9226 t=-46.676）上全面显著胜出。官方结论：成立。

## 探索实验结论
- **官方结论标签**：`成立`
- **独立评审人次**：3 名独立只读评审员
- **实验产物**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 3 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：3 名独立评审确认 Neumann 离散散度/梯度伴随与稳定步长 tau=0.24<0.25 正确，并建议补全 Savitzky-Golay 与 Gaussian 边缘区配对检验进入 H1 门控；V3 已补齐全部 6 项配对 t 检验并重跑验证，成立结论稳健。

## 权威参照
- [Chambolle, A. (2004) — An Algorithm for Total Variation Minimization and Applications, JMIV 20](https://link.springer.com/article/10.1023/B:JMIV.0000011325.36760.1e)
- [Rudin, L. I., Osher, S. & Fatemi, E. (1992) — Nonlinear total variation based noise removal algorithms, Physica D 60](https://www.sciencedirect.com/science/article/pii/016727899290242F)
- [Savitzky, A. & Golay, M. J. E. (1964) — Smoothing and Differentiation of Data by Simplified Least Squares Procedures](https://pubs.acs.org/doi/10.1021/ac60214a047)
