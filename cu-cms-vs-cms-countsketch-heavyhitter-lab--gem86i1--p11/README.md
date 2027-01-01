# Conservative-Update CMS vs 标准 CMS 与 Count-Sketch 12 种子流统计探索实验室

- **项目编号**：`cu-cms-vs-cms-countsketch-heavyhitter-lab--gem86i1--p11`（批次 `20270101-gem-86i1` / 槽位 `P11`）
- **分类**：D · 探索研发与对照基准实验室
- **状态**：已完成（V3）｜独立评审数：3
- **入口文件**：`run_experiment.py`

## 简介
在等内存预算（d=4, w=256）与 12 独立种子（df=11, t_crit=2.201）下，评估 Top-100 重尾键 + 100 随机尾键的相对 L1 误差：纯插入 Zipf 1.2（-69.3%, t=+88.52）与 Zipf 0.8（-70.0%, t=+101.48）显著超越标准 CMS；但在 60% 扣减的 Turnstile 有符号流中 CU-CMS 误差暴涨至 0.8393（标准 CMS 0.1486, Count-Sketch 0.1521, t=-4.44）。官方结论：有条件成立。

## 探索实验结论（12 独立种子，df=11，t_crit=2.201）
- **官方结论标签**：`有条件成立`
- **实验脚本**：`python3 run_experiment.py`
- **结果数据**：`experiment_results.json`

![基准对比图](benchmark_plot.png)

## V0–V3 迭代摘要
- **V0**：与历史 1,360 项零重叠查重并完成 `lab/coordination` 登记。
- **V1**：核心代码落地与自动化自测/基准验证通过。
- **V2**：完成 3 名独立只读评审。
- **V3**：根据 3 名独立评审意见修复：移除第 165 行冗余死代码分支、将评测键集合严格对齐为 Top-100 重键 + 100 随机尾键、完善 paired_t 零方差保护并改用自适应图表纵轴，重跑 12 种子并视觉复验图表。

## 权威参照（≥ 3 项）
- [Estan, C. & Varghese, G. (2002) — New Directions in Traffic Measurement and Accounting, ACM SIGCOMM](https://doi.org/10.1145/633025.633056)
- [Cormode, G. & Muthukrishnan, S. (2005) — An Improved Data Stream Summary: The Count-Min Sketch, J. Algorithms 55(1)](https://doi.org/10.1016/j.jalgor.2003.12.001)
- [Charikar, M., Chen, K. & Farach-Colton, M. (2002) — Finding Frequent Items in Data Streams, ICALP](https://doi.org/10.1007/3-540-45465-9_59)
