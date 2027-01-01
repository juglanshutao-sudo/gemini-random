# SwissTable H2 控制字节分组探测 vs 线性探测、Robin Hood 与链地址法哈希表探索实验

- **项目编号**：`swiss-table-ctrl-vs-linear-robinhood-dict-lab--gem88k3--p13`
- **所属批次**：`20270101-gem-88k3` (`P13`)
- **类别**：D — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成，独立评审：3 名）

## 项目摘要

12 种子哈希表负载因子梯度实验（cap=4096, α∈{0.50,0.75,0.85}, df=11, t_crit=2.201）：SwissTable 7-bit H2 控制字节过滤将全键比较次数显著压低至 0.546 / 0.593 / 0.636 次/查询，较线性探测（1.551 / 5.001 / 12.113）减少 64.80%–94.75%（t=40.835/48.829/20.637）并显著优于 Robin Hood（t=40.701/58.355/27.876）；但在无硬件 SIMD 的纯 Python 标量循环中墙钟耗时反而更慢（2.26–3.40ms vs 0.75–1.80ms, t=200.0/43.5/22.6）。官方结论：有条件成立。

## 探索实验与官方结论

- **官方结论标签**：`有条件成立`
- **独立评审数**：3 名
- **结果文件**：`results.json`、`benchmark_plot.png`

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 3 名独立只读子智能体评审。
- **V3**：根据 3 名独立评审意见完成 V3 修复：为 SwissTableSim 增加 DELETED (0xFE) 墓碑删除与槽位复用逻辑、添加满表 RuntimeError 防死循环保护与自测断言，并在 results.json 补录墙钟时间配对 t 统计量。

## 权威参考（≥3）

- [Abseil C++ Library — Swiss Tables Design Notes (Matt Kulukundis, CppCon 2017)](https://abseil.io/about/design/swisstables)
- [Celis, P. (1986) — Robin Hood Hashing, PhD Thesis, University of Waterloo (CS-86-14)](https://cs.uwaterloo.ca/research/tr/1986/CS-86-14.pdf)
- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching (2nd Ed., Section 6.4: Hashing)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
