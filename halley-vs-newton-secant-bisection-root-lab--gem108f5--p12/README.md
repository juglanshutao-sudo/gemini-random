# Halley 三阶求根法 vs Newton/Secant/Bisection 单根与重根收敛对照实验

- **项目编号**：`halley-vs-newton-secant-bisection-root-lab--gem108f5--p12`
- **所属批次**：`20270102-gem-108f5`（P12 / 探索研发与统计对照实验）
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成 · 3 名独立评审）

## 项目简介

12 独立种子对照实验（3 道单根方程 + m=3 重根压力测试，TOL=1e-12）：Halley 单根迭代数显著少于 Newton（2.94 vs 4.69, t=-18.84），m=3 重根迭代仍优于 Newton（13.25 vs 22.17, t=-59.99），但单根总标量评估次数（9.83）高于 Secant（8.06, t=+12.87），诚实判定为【有条件成立】。

## 官方实验结论

- **结论标签**：`有条件成立`
- **统计规范**：12 独立随机种子，双侧配对 t 检验（`df=11`, `t_crit=2.201`, `α=0.05`），完整原始数据见 `results.json`，三联图见 `benchmark_plot.png`。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：3 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用 3 名独立评审 MAJOR 修复：修正二分法终止条件为严格区间半宽 0.5*(b-a)<TOL（消除 m=3 重根因残差平坦提前在 it=12 退出的伪影，修复后为 it=41.00）；采用符号比较替代乘积判号；修正 Halley/Newton 终步 evals 计数并断言 m=3 全部收敛；新增已否证分支并重绘图表。

## 权威参照

- [Scavo & Thoo (1995): On the geometry of Halley's method (American Mathematical Monthly)](https://doi.org/10.1080/00029890.1995.12004594)
- [Traub (1964): Iterative Methods for the Solution of Equations](https://books.google.com/books?id=33hQAAAAMAAJ)
- [Wikipedia: Halley's method](https://en.wikipedia.org/wiki/Halley%27s_method)
