# P12 · Simulated Annealing vs Hill Climbing / Tabu Search / Random 2-opt TSP 探索实验

- **项目 ID**：`simulated-annealing-vs-hillclimb-tabu-random-tsp-lab--gem74w8--p12`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：D · 探索性算法与系统科学基准实验
- **状态**：已完成（V3）
- **独立评审人数**：3 名
- **入口文件**：`experiment.py`
- **官方结论标签**：`有条件成立`

## 项目简介

12 种子等预算（N=45 城市, 2,200 次评估, df=11, t_crit=2.201）欧氏 TSP 元启发式对照实验：Simulated Annealing 在 R1 均匀方格（635.29 vs 667.50/734.20/1952.07, t=-2.509/-6.555/-47.547）与 R3 同心环（571.10 vs 602.11/689.17/1665.57, t=-2.202/-6.811/-43.283）下均显著优于全部 3 基线；在 R2 四岛聚类（469.19 vs 505.52, t=-1.778, p>0.05）下均值最优但对多重启爬山法未达 p<0.05 显著性。官方结论：有条件成立（2/3 工况全胜）。

## 基准实验图表

![Benchmark Plot](./benchmark_plot.png)

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：3 名独立评审员（A/B/C 全部 PASS_WITH_MINOR）：核验等评估预算设置公平、12 种子配对 t 检验准确（R2 对 HC 的 t=-1.778 诚实未判显著）；建议改为动态 ylim 并在图标题中显式标注 df=11, t_crit=2.201。
4. **V3（修复与复验）**：采用动态 ylim=1.18*max 并在图表标题补齐 df=11, t_crit=2.201，重跑 12 种子基准并完成视觉验收。

## 运行方式

运行 `python3 experiment.py` 复现 12 种子 TSP 对照实验并生成 `results.json` 与 `benchmark_plot.png`。

## 权威参考资料

- [Kirkpatrick, S., Gelatt, C. D. & Vecchi, M. P. (1983) — Optimization by Simulated Annealing, Science 220(4598)](https://www.science.org/doi/10.1126/science.220.4598.671)
- [Glover, F. (1989) — Tabu Search—Part I, ORSA Journal on Computing](https://pubsonline.informs.org/doi/10.1287/ijoc.1.3.190)
- [Applegate, D. L. et al. — The Traveling Salesman Problem: A Computational Study](https://www.math.uwaterloo.ca/tsp/)
