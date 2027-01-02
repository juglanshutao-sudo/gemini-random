# Cocktail Shaker Sort vs 冒泡 / 地精 / 插入排序 12 种子尾端乌龟元素探索实验

- **项目编号**：`cocktail-shaker-vs-bubble-gnome-insertion-lab--gem112j9--p12`
- **所属批次**：`20270102-gem-112j9`（槽位 `P12`）
- **分类**：`D` — 探索研发与对照实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`3`

## 项目简介

12 种子对照实验（n=500, median-of-5 计时, df=11, t_crit=2.201）：在含 12 个尾端小值「乌龟」元素的负载（turtle_tail）上，Cocktail Shaker 仅需 12174.83 次比较（0.722 ms），较单向冒泡排序（124746.67）降低 90.24%（t=99292.96）；但插入排序在全部 3 类负载上均显著更优（turtle_tail 仅 6394.08 次比较，t=3807.64）。官方结论：有条件成立。

## 探索研发结论

- **官方结论**：`有条件成立`
- **实验产物**：`experiment.py`、`results.json`、`benchmark_plot.png`（12 种子可复现、预热+5 次中位数计时、配对 t 检验 `df=11, t_crit=2.201`）

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：3 名独立评审（A/B/C 均给 PASS_WITH_FIXES）：C 精确复现 90.24% 降幅与全部 t 统计量（差值 0.00e+00）；指出 swaps_mean 对插入排序实为元素移位（shifts）需更名、单次计时波动导致对数图下误差棒截断。
- **V3**：将字段更名为 swaps_or_shifts_mean 并附加 metric_note 说明、升级预热+5 次中位数计时、对数坐标下误差棒安全钳位、持久化 raw_per_seed；复跑后图表视觉检查清晰无截断，结论维持「有条件成立」。

## 权威参照（≥3）

- [Knuth, D. E. (1998) — TAOCP Vol. 3 §5.2.2 Sorting by Exchanging (Cocktail-Shaker Sort)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Astrachan, O. (2003) — Bubble Sort: An Archaeological Algorithmic Analysis (ACM SIGCSE)](https://doi.org/10.1145/611892.611918)
- [Sarbazi-Azad, H. (2000) — Stupid Sort (Gnome Sort): A New Sorting Algorithm](https://dickgrune.com/Programs/gnomesort.html)
