# 随机化 Halton 拟蒙特卡洛（QMC）vs 伪随机 MC / 拉丁超立方（LHS）12 种子数值积分探索实验

- **项目编号**: `quasi-monte-carlo-halton-vs-mc-stratified-lab--gem105c2--p13`
- **批次**: `20270102-gem-105c2`（槽位 `P13`）
- **分类**: D · 探索研发与对照实验
- **入口文件**: `experiment.py`
- **当前阶段**: V3（已完成，独立评审 3 名）

## 项目简介

12 种子 N=1024 数值积分实验：Cranley-Patterson 随机化 Halton 在 d=2, 4, 12 上均显著优于朴素 PRNG MC（MAE 0.000744 / 0.002837 / 0.022769 vs 0.019229 / 0.020693 / 0.062964），且在 d=2, 4 显著优于 LHS（t=2.67, 3.93）；但在 d=12 时 Halton 与 LHS 差异无统计显著性（t=0.55 < 2.201），体现高维素数基相关退化。官方结论：有条件成立。

## 探索实验官方结论

- 官方结论标签：**有条件成立**
- 独立评审数量：**3 名**（Reviewer-A / Reviewer-B / Reviewer-C）
- 实验结果图表：`benchmark_plot.png` 与 `results.json`

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 A/C PASS、独立评审 B（NEEDS_FIX）：指出 d=12 下 Halton 相对 LHS 仅 t=0.55 不显著，原结论「成立」偏乐观且缺少 per_seed 数组与 LHS 配对检验；建议诚实降级为「有条件成立」并补充数值标签。
4. **V3**: 新增全维度 paired_t_lhs_minus_halton 与 per_seed 原始数组，按实证边界诚实修订官方结论为「有条件成立」，在图表横轴标注 vs LHS 的 t 值并补齐对数柱状图数值标签。

## 权威参照（≥ 3 项）

- [Halton, J. H. (1960) — On the Efficiency of Certain Quasi-Random Sequences of Points in Evaluating Multi-Dimensional Integrals](https://doi.org/10.1007/BF01386213)
- [Cranley, R. & Patterson, T. N. L. (1976) — Randomization of Number Theoretic Methods for Multiple Integration (SIAM JNA)](https://doi.org/10.1137/0713071)
- [Owen, A. B. — Monte Carlo Theory, Methods and Examples (QMC & Randomized QMC Chapters)](https://artowen.su.domains/mc/)
