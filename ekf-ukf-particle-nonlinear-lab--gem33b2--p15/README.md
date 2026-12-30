# P15 — 强非线性双峰状态估计中线性 KF、EKF、UKF 与粒子滤波（SIR）对照探索实验室

- **项目 ID**：`ekf-ukf-particle-nonlinear-lab--gem33b2--p15`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`D`（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **当前状态**：已完成（V3）

## 概述

在 12 组固定随机种子（3301..3312，80 步 × 10 轨迹/种子）下对比 Linear-KF、EKF、UKF 与 Particle-Filter-300（系统重采样）：在强非线性二次观测双峰场景中，PF-300（RMSE=4.589）大幅击败 EKF（20.995, t=-16.7786, 12/12 胜）与 UKF（11.235, t=-22.6346, 12/12 胜）；在温和非线性下 UKF（0.763）亦显著优于 Linear-KF（6.312, t=-52.8833, 12/12 胜），官方结论：成立。

## 探索实验官方结论

- **官方结论标签**：`成立`
- **随机种子**：`3301..3312`（12 种子固定配对 t 检验，df=11，临界值 `t_crit=2.201`）
- **产物**：`experiment.py`、`results.json`、`benchmark_plot.png`（已视觉检查）

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`experiment.py`）与自动化测试/数值基准验证。
- **V2**：3 名独立评审员（#1/#2/#3）均验证解析雅可比与有限差分自测（2/2 PASSED）、Unscented 权重求和及系统重采样无偏性，一致认可「成立」结论；指出高非高斯双峰下 EKF 线性化发散（20.995 劣于 Linear-KF 16.191）属于经典理论现象。
- **V3**：在 README 与报告中完整记录双峰观测下 EKF 线性化发散机理与 12 种子统计复验结果，复验 --self-test 2/2 PASSED 及图表视觉检查通过。

## 权威参照

- [Gordon, N. J., Salmond, D. J., & Smith, A. F. M. (1993) — Novel approach to nonlinear/non-Gaussian Bayesian state estimation (Bootstrap PF), IEE Proc. F](https://doi.org/10.1049/ip-f-2.1993.0015)
- [Julier, S. J. & Uhlmann, J. K. (1997) — New extension of the Kalman filter to nonlinear systems (UKF), SPIE](https://doi.org/10.1117/12.280797)
- [Arulampalam, M. S. et al. (2002) — A tutorial on particle filters for online nonlinear/non-Gaussian Bayesian tracking, IEEE TSP](https://doi.org/10.1109/78.978374)
