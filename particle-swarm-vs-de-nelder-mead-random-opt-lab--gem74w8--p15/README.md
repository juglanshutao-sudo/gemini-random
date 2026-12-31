# P15 · Particle Swarm Optimization (PSO) vs DE / Nelder-Mead / Random Search 黑盒优化探索实验

- **项目 ID**：`particle-swarm-vs-de-nelder-mead-random-opt-lab--gem74w8--p15`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：D · 探索性算法与系统科学基准实验
- **状态**：已完成（V3）
- **独立评审人数**：3 名
- **入口文件**：`experiment.py`
- **官方结论标签**：`有条件成立`

## 项目简介

12 种子等函数评估预算（D=6, FE=2,400, df=11, t_crit=2.201）连续黑盒优化探索实验：PSO 在 R1 平移球面（<1e-6 vs DE 1.0e-5 / NM <1e-6 / Random 4.925, t=-3.159/-2.535/-12.841）与 R3 多峰 Rastrigin（3.736 vs DE 16.643 / NM 9.286 / Random 30.363, t=-9.438/-3.440/-20.252）下显著优于全部 3 基线；但在 R2 狭谷 Rosenbrock 下多重启单纯形 Nelder-Mead 显著胜出（0.198 vs PSO 1.908, t=+3.688）。官方结论：有条件成立（2/3 工况全胜）。

## 基准实验图表

![Benchmark Plot](./benchmark_plot.png)

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：3 名独立评审员（A: PASS_WITH_MINOR; B: PASS; C: NEEDS_FIX）：评审员 C 发现关键统计计数缺陷——R1_Shifted_Sphere 中 PSO 相对 Nelder-Mead 的微小显著优势（mean_diff=-1.11e-7, t=-2.535）在 5 位小数舍入后变为 -0.0 导致 mean_diff_obj < 0 判假，使 regimes_pso_won_all 被误计为 1/3 而非真实 2/3；另指出 Nelder-Mead 反射/扩张/收缩点写入 simplex[-1] 前未做箱约束截断。
4. **V3（修复与复验）**：修复 paired_t_test 微小差值保留 10 位小数并将胜出判据改为 t_stat < -T_CRIT_DF11 且 significant_p05，同时在 Nelder-Mead 反射/扩张/收缩阶段对 xr/xe/xc 执行箱约束截断，并在图标题补齐 df=11, t_crit=2.201；重跑 12 种子实测 regimes_pso_won_all=2/3 并完成图表视觉验收。

## 运行方式

运行 `python3 experiment.py` 复现 12 种子黑盒优化对照实验并生成 `results.json` 与 `benchmark_plot.png`。

## 权威参考资料

- [Kennedy, J. & Eberhart, R. (1995) — Particle Swarm Optimization, Proc. IEEE ICNN](https://ieeexplore.ieee.org/document/488968)
- [Storn, R. & Price, K. (1997) — Differential Evolution – A Simple and Efficient Heuristic, J. Global Optimization 11(4)](https://link.springer.com/article/10.1023/A:1008202821328)
- [Nelder, J. A. & Mead, R. (1965) — A Simplex Method for Function Minimization, The Computer Journal 7(4)](https://academic.oup.com/comjnl/article/7/4/308/354237)
