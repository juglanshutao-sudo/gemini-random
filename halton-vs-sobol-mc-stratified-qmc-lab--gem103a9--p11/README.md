# 低差异准蒙特卡洛积分（Halton vs Owen-Sobol vs LHS 分层 vs 朴素 MC）12 种子对照实验

- **项目编号**：`halton-vs-sobol-mc-stratified-qmc-lab--gem103a9--p11`
- **所属批次**：`20270102-gem-103a9`（槽位 `P11`）
- **分类**：D（探索研发与对照实验）
- **入口文件**：`experiment.py`
- **迭代阶段**：V3（已完成）
- **独立评审数**：3
- **官方实验结论**：`有条件成立`

## 项目简介

12 种子（N=2048，d=4 与 d=12 维度）可分离光滑被积函数探索实验：在 d=4 时 Cranley-Patterson 随机平移 Halton（7.17e-04）显著优于 LHS（3.23e-03，t=−3.24）与朴素 MC（8.52e-03，t=−4.09），但显著弱于 Owen 置乱 Sobol（2.38e-05，t=+6.06）；在 d=12 时 Halton（1.58e-03）显著优于朴素 MC（1.15e-02，t=−3.48），但未能显著超越 Owen-Sobol（4.45e-04，t=+1.86，df=11，t_crit=2.201）。官方结论：有条件成立。

## V3 评审修复与复验

综合 3 名独立评审（Reviewer-A/B/C）修正函数文档字符串与实际被积式一致、清理冗余分支并将 verdict 判据显式纳入 halton_beats_lhs_4、将对数坐标图下侧误差棒安全截断消除越界裁剪，复跑实验并视觉复审 benchmark_plot.png 确认清晰无重叠，结论维持“有条件成立”。

## 权威参照（≥3）

- [Owen, A. B. (1995): Randomly Permuted (t,m,s)-Nets and (t,s)-Sequences (Monte Carlo and Quasi-Monte Carlo Methods)](https://doi.org/10.1007/978-1-4612-2552-2_19)
- [SciPy Documentation — scipy.stats.qmc (Halton, Sobol, LatinHypercube)](https://docs.scipy.org/doc/scipy/reference/stats.qmc.html)
- [Caflisch, R. E. (1998): Monte Carlo and quasi-Monte Carlo methods (Acta Numerica)](https://doi.org/10.1017/S0962492900002804)
