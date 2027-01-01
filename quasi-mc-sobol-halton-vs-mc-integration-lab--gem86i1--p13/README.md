# 随机化拟蒙特卡洛 (Scrambled Sobol & Shifted Halton) vs 朴素 MC 与分层/LHS 12 种子积分实验室

- **项目编号**：`quasi-mc-sobol-halton-vs-mc-integration-lab--gem86i1--p13`（批次 `20270101-gem-86i1` / 槽位 `P13`）
- **分类**：D · 探索研发与对照基准实验室
- **状态**：已完成（V3）｜独立评审数：3
- **入口文件**：`run_experiment.py`

## 简介
在 N=1024 采样预算与 12 种子下对比四种数值积分法：光滑 2D 上 Owen 置乱 Sobol (RMSE=0.00007, 297.50x, t=+4.57) 与位移 Halton (0.00174, 11.29x, t=+4.17) 均大幅超越朴素 MC (0.01969)；不连续 2D 四分圆盘仍保持 >8x；高维 12D 乘积+交互项上 Sobol 维持 6.02x (t=+2.71)，但位移 Halton 因大素数基相关性退化至 2.62x (t=+1.52, 不显著)。官方结论：有条件成立。

## 探索实验结论（12 独立种子，df=11，t_crit=2.201）
- **官方结论标签**：`有条件成立`
- **实验脚本**：`python3 run_experiment.py`
- **结果数据**：`experiment_results.json`

![基准对比图](benchmark_plot.png)

## V0–V3 迭代摘要
- **V0**：与历史 1,360 项零重叠查重并完成 `lab/coordination` 登记。
- **V1**：核心代码落地与自动化自测/基准验证通过。
- **V2**：完成 3 名独立只读评审。
- **V3**：根据 3 名独立评审意见补全真实 scipy.stats.qmc Owen-Scrambled Sobol 基线、修正 12D 被积函数注释、为对数柱状图添加 ±1 SD 误差棒与 (n.s.) 显著性标注，并优化极小值科学计数法显示。

## 权威参照（≥ 3 项）
- [Owen, A. B. (1995) — Randomly Permuted (t,m,s)-Nets and (t,s)-Sequences, Monte Carlo and Quasi-Monte Carlo Methods](https://doi.org/10.1007/978-1-4612-2552-2_19)
- [Caflisch, R. E. (1998) — Monte Carlo and quasi-Monte Carlo methods, Acta Numerica 7: 1–49](https://doi.org/10.1017/S0962492900002804)
- [SciPy Reference — scipy.stats.qmc.Sobol](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.qmc.Sobol.html)
