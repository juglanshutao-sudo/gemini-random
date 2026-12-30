# 探索研发：第 k 小选择算法 Lomuto vs 三数取中 Quickselect vs BFPRT vs 堆选择跨分布基准实验室

- **项目 ID**：`select-quickselect-vs-bfprt-heap-lab--gem21b8--p12`
- **所属批次**：`20261230-gem-21b8`（槽位 `P12`）
- **分类**：E — 探索性算法与基准研究
- **定位与评审**：探索研发（3 名独立评审，官方结论：`部分成立`）
- **入口文件**：`select_bench_lab.py`

## 项目简介

12 种子可复现实验在均匀随机、近乎有序对抗输入与小 k Top-10（N=3000）三种分布下对比 Lomuto Quickselect、三数取中 Quickselect、最坏线性时间 BFPRT 与 C 扩展 heapq.nsmallest 的延迟与常数因子边界。

## 运行与验证

运行 `python3 select_bench_lab.py --self-test` 或 `python3 select_bench_lab.py` 复现 12 种子基准与图表。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审确认 4 种算法在 12 种子全部输入上与排序真值完全一致，IQR 统计完整，结论诚实无误：实测三数取中在近乎有序输入较 Lomuto 加速 72.57×、BFPRT 加速 21.24×（H1 通过），但均匀随机上 BFPRT/Med3 仅 1.77×（未达 2.0×，H2 未通过），Top-10 上 heapq 较 Med3 加速 6.10×（H3 通过）。
- **V3**：保持经 3 名独立评审验证的 12 种子基准结果与可视化图表，官方结论诚实维持「部分成立」。

## 权威参照

- [Blum, Floyd, Pratt, Rivest & Tarjan (1973) — Time Bounds for Selection (JCSS)](https://www.sciencedirect.com/science/article/pii/S0022000073800339)
- [C. A. R. Hoare (1961) — Algorithm 65: FIND (Communications of the ACM)](https://dl.acm.org/doi/10.1145/366622.366647)
- [Cormen et al. (CLRS) — Medians and Order Statistics (Chapter 9)](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
