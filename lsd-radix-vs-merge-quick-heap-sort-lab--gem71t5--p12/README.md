# P12 · Base-256 LSD 基数排序 vs 归并 / 三路快排 / 堆排序探索实验

- **项目 ID**：`lsd-radix-vs-merge-quick-heap-sort-lab--gem71t5--p12`
- **所属批次**：`20261231-gem-71t5`（阶段 `V3 已完成`）
- **类别**：D · 探索性算法基准、可证伪假设与统计实验
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方结论**：`部分成立`

## 项目简介

探索研发项目（N=2000，12 种子，df=11 配对 t 检验）：检验 Base-256 LSD 基数排序在不同键宽与重复率下相对三大比较排序的真实边界。实测 R1 16-bit（8512 vs Merge 41369）与 R3 64-bit（34048 vs Merge 41358.75, t=-1108.04）操作数均显著更低，但 R3 Python 墙钟耗时反被归并排序反超（2.254ms vs 1.909ms）；R2 4 值高重复 32-bit 下三路快排（12791.42）显著击败 LSD-256（17024.0, t=+6.81）。官方结论：部分成立。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,120 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能、自测脚本或多基线实验实现与首轮验证。
- **V2**：3 名独立评审员（A/B/C）验证 12 种子结果 100% 比特级可复现且图表清晰，建议在 verdict_reason 中显式披露 R3 64-bit 8 趟扫描的 Python 墙钟耗时倒挂现象。
- **V3**：在 verdict_reason 透明披露 R3 抽象操作数领先但墙钟耗时反超归并排序的工程边界并重跑复验；官方结论保持「部分成立」。

## 权威参照

- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching (2nd ed.), §5.2.5 Radix Sorting](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Bentley, J. L. & McIlroy, M. D. (1993) — Engineering a Sort Function, Software: Practice and Experience 23(11), 1249–1265](https://doi.org/10.1002/spe.4380231105)
- [Sedgewick, R. & Wayne, K. (2011) — Algorithms (4th ed.), Ch. 2 & Ch. 5.1 String/Radix Sorts, Addison-Wesley](https://algs4.cs.princeton.edu/51radix/)
