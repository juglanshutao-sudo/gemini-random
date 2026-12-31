# 黄金分割搜索 vs 三分法/斐波那契/9点网格缩放 12 种子探索实验

- **项目编号**：`golden-section-vs-ternary-fib-grid-opt-lab--gem61g4--p15`（批次 `20261231-gem-61g4` · 槽位 `P15`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **当前阶段**：V3（已完成）
- **官方实验结论**：`成立`（12 种子 `SEEDS=6101..6112`，`df=11, t_crit=2.201`，3 名独立评审交叉核验）
- **实测数据与图表**：`results.json`、`benchmark_plot.png`

## 项目概述

在 12 种子 × 3 单峰一维优化问题（shifted_quadratic、asym_log_barrier、nonsmooth_v_valley，容差 1e-7）上对比黄金分割、斐波那契、三分法与 9 点网格缩放的函数求值次数与精度。实测三场景下全部确定性收敛且最大绝对误差 ≤ 7.34e-8：黄金分割仅需 41.0 次求值，较三分法（92.0 次）节省 55.4%、较 9 点网格（108.0 次）节省 62.0%，仅略多于理论下界斐波那契（39.0 次）。官方结论：成立。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：3 名独立评审员（A/B/C）完成交叉核验：评审员 B/C 均评 PASS（评审员 C 逐比特复现 41/39/92/108 次求值、零方差确定性标记及最大误差 `<=7.34e-8`，确认“成立”结论无懈可击、图表清晰）；评审员 A 评 PASS_WITH_FIXES，建议为优化器入口增加 `a < b` 与 `tol > 0` 参数校验。
- **V3**：在 `golden_section` 入口增加 `a >= b or tol <= 0` 参数防呆校验，重跑 12 种子实验确认全部数值、确定性标记与“成立”结论逐比特一致。

## 权威参考资料

- [Kiefer, J. (1953) — Sequential Minimax Search for a Maximum, Proc. AMS 4(3):502–506](https://www.ams.org/journals/proc/1953-004-03/S0002-9939-1953-0055639-3/)
- [Press, W. H. et al. (2007) — Numerical Recipes (3rd ed.), §10.2 Golden Section Search in One Dimension](https://numerical.recipes/)
- [Nocedal, J. & Wright, S. J. (2006) — Numerical Optimization (2nd ed.), Springer](https://link.springer.com/book/10.1007/978-0-387-40065-5)
