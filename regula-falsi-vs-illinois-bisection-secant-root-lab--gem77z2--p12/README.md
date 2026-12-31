# 非线性求根：Illinois 改进试位法 vs Regula Falsi / Bisection / Secant 探索实验

- **项目 ID**：`regula-falsi-vs-illinois-bisection-secant-root-lab--gem77z2--p12`
- **所属批次**：`20270101-gem-77z2`（槽位 `P12`）
- **类别**：`E` — 探索研发与统计基准实验
- **属性标签**：探索研发（官方结论：成立）
- **当前阶段**：`V3`（已完成，独立评审数：3）

## 项目简介

12 种子（7701–7712，tol=1e-10）可复现实验比较 Illinois 法与经典 Regula Falsi、二分法、割线法在温和三次、陡峭指数与高次幂 x^11 三类函数上的求值次数与收敛率。Illinois 在全部 36/36 实例中 100% 收敛且高次幂仅需 21.17 次求值（较 Regula Falsi 600 次触顶降低 28.3×，t=-2793.68；较二分法 35.58 次降低 1.68×，t=-19.67；而割线法 0% 发散），故判为「成立」。

## 探索实验结论与图表

- **官方结论标签**：`成立`
- **实验配置**：12 独立随机种子（7701–7712），配对 t 检验（df=11，t_crit=2.201），原始结果保存在 `results.json`，可视化图表保存在 `benchmark_plot.png`。

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代记录

- **V0**：需求立项、架构设计与参照调研
- **V1**：核心功能/实验脚本与可视化原型实现
- **V2**：自动化单测/12种子基准实验、图表检查与独立评审
- **V3**：响应独立评审 Minor 建议：为 Regula Falsi 补齐区间宽度终止条件 `abs(b-a)<=1e-12`，在图表面板 1 以斜线填充明确区分割线法 `DIVERGED (0/12)` 提前发散与试位法 `cap` 触顶，并调高面板 2 图例留白避免遮挡，复跑并视觉验收通过。

## 权威参照（≥ 3）

- [Dowell, M. & Jarratt, P. (1971) A modified regula falsi method for computing the root of an equation — BIT Numerical Mathematics](https://link.springer.com/article/10.1007/BF01934364)
- [Burden, R. L. & Faires, J. D. — Numerical Analysis (Root-Finding Methods)](https://www.cengage.com/c/numerical-analysis-10e-burden/)
- [Brent, R. P. (1973) Algorithms for Minimization without Derivatives — Dover / Prentice-Hall](https://maths-people.anu.edu.au/~brent/pub/pub011.html)
