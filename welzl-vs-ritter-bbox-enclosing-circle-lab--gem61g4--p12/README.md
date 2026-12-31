# Welzl 精确最小包围圆 vs Ritter/Centroid/BBox 启发式 12 种子探索实验

- **项目编号**：`welzl-vs-ritter-bbox-enclosing-circle-lab--gem61g4--p12`（批次 `20261231-gem-61g4` · 槽位 `P12`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **当前阶段**：V3（已完成）
- **官方实验结论**：`有条件成立`（12 种子 `SEEDS=6101..6112`，`df=11, t_crit=2.201`，3 名独立评审交叉核验）
- **实测数据与图表**：`results.json`、`benchmark_plot.png`

## 项目概述

在 12 种子 × 3 几何分布（uniform_square、anisotropic_gaussian、triangle_ring_outliers）上对照精确 Welzl 算法与 Ritter、Centroid、BBox 三种线性启发式。Welzl 仅在 triangle_ring_outliers 上显著降低包围圆面积 ≥5%（537.27 vs Ritter 702.02，1.306×，t=-23.11），而在 uniform_square（1.008×，t=-2.066 不显著）与 anisotropic_gaussian（1.00042×，t=-1.475 不显著）上 Ritter 已接近最优。官方结论：有条件成立（1/3 场景显著胜出）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：3 名独立评审员（A/B/C）完成交叉核验：评审员 B/C 均评 PASS（评审员 C 逐比特复现三场景面积比与 t 统计量至 0.000e+00，确认“有条件成立”结论诚实严谨、图表清晰）；评审员 A 评 PASS_WITH_FIXES，建议对空点集 `pts=[]` 增加 `ValueError` 防护。
- **V3**：在 `welzl_iterative` 与 `ritter_circle` 入口增加空点集防呆校验，重跑 12 种子实验确认所有指标与“有条件成立”结论完全一致。

## 权威参考资料

- [Welzl, E. (1991) — Smallest Enclosing Disks (Balls and Ellipsoids), LNCS 555:359–370](https://link.springer.com/chapter/10.1007/BFb0038202)
- [Ritter, J. (1990) — An Efficient Bounding Sphere, Graphics Gems, Academic Press, pp. 301–303](https://www.realtimerendering.com/resources/GraphicsGems/)
- [de Berg, M. et al. (2008) — Computational Geometry: Algorithms and Applications (3rd ed.), §4.7](https://link.springer.com/book/10.1007/978-3-540-77974-2)
