# Strand Sort vs 归并排序 / 插入排序 / 自然归并排序 12 种子自适应比较探索实验

- **项目编号**：`strand-sort-vs-merge-insertion-timsort-lab--gem112j9--p11`
- **所属批次**：`20270102-gem-112j9`（槽位 `P11`）
- **分类**：`D` — 探索研发与对照实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`3`

## 项目简介

12 种子对照实验（n=900, median-of-5 计时, df=11, t_crit=2.201）：在 3 路交错递增序列（interleaved_runs）上，Strand Sort 仅需 3260.42 次比较（0.209 ms），显著低于归并排序（5721.42, t=70.14）、自然归并排序（6459.08, t=81.88）与插入排序（7623）；但在均匀随机与近逆序输入下退化至 32873.92 与 392245.58 次比较，显著劣于归并排序。官方结论：有条件成立。

## 探索研发结论

- **官方结论**：`有条件成立`
- **实验产物**：`experiment.py`、`results.json`、`benchmark_plot.png`（12 种子可复现、预热+5 次中位数计时、配对 t 检验 `df=11, t_crit=2.201`）

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：3 名独立评审（A/B/C 均给 PASS_WITH_FIXES）：C 完整复现配对 t 检验（差值 0.00e+00）；共同指出 ip.pop(0) 存在 O(n) 头部弹栈开销、单次计时方差偏大引发对数坐标误差棒下溢截断、图例 NaturalMerge 勿混称 Timsort、reverse_sorted 实为含 15 次交换的近逆序。
- **V3**：改用 ip[0]/ip[1:] 消除 pop(0)、升级为预热+5 次中位数计时、对数坐标下误差棒安全钳位、持久化 raw_per_seed 并修正图例与坐标标签；复跑后图表视觉检查零截断，结论维持「有条件成立」。

## 权威参照（≥3）

- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Estivill-Castro, V. & Wood, D. (1992) — A Survey of Adaptive Sorting Algorithms (ACM Computing Surveys)](https://doi.org/10.1145/146370.146381)
- [NIST Dictionary of Algorithms and Data Structures — Strand Sort](https://xlinux.nist.gov/dads/HTML/strandSort.html)
