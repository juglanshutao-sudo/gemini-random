# Owen 扰动 Sobol 与 Halton 准蒙特卡洛 vs 拉丁超立方与标准 MC 高维积分实验

- **项目编号**：`sobol-halton-qmc-vs-stratified-mc-quad-lab--gem108f5--p13`
- **所属批次**：`20270102-gem-108f5`（P13 / 探索研发与统计对照实验）
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成 · 3 名独立评审）

## 项目简介

12 独立种子可复现实验（可分离指数积分 d=4 与 d=12，N∈{256,1024,4096}）：真实 Owen 扰动 Sobol QMC 在 d=4, N=4096 相对标准 MC 实现 515.59× RMSE 降幅（3.14e-6 vs 1.62e-3, t=-12.55），且显著优于 LHS（t=-9.30）；在 d=12 高维场景优势衰减至 30.55×（Halton 从 20.61× 降至 6.81×），诚实判定为【有条件成立】。

## 官方实验结论

- **结论标签**：`有条件成立`
- **统计规范**：12 独立随机种子，双侧配对 t 检验（`df=11`, `t_crit=2.201`, `α=0.05`），完整原始数据见 `results.json`，三联图见 `benchmark_plot.png`。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：3 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用 3 名独立评审 MAJOR 修复：引入真实 scipy.stats.qmc.Sobol(scramble=True) 与 Halton-QMC/LHS/MC 四方对照；将被积函数准确更名为 separable_exp_exact 并加 c=0 保护；增加 mean_diff<0 方向检验与已否证分支；修正 Panel 1 整数刻度 [256,1024,4096] 并为 Panel 2/3 补充误差棒。

## 权威参照

- [Sobol (1967): On the distribution of points in a cube and the approximate evaluation of integrals](https://doi.org/10.1016/0041-5553(67)90144-9)
- [Art B. Owen (1995): Randomly permuted (t,m,s)-nets and (t,s)-sequences (Monte Carlo & QMC)](https://doi.org/10.1007/978-1-4612-2552-2_19)
- [Caflisch (1998): Monte Carlo and quasi-Monte Carlo methods (Acta Numerica)](https://doi.org/10.1017/S0962492900002804)
