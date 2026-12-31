# P11 · 开放寻址线性探测 vs 二次探测 / 双重哈希 / 拉链法高负载退化探索实验

- **项目 ID**：`open-addressing-linear-vs-quadratic-double-chaining-lab--gem70s4--p11`
- **所属批次**：`20261231-gem-70s4`（阶段 `V3` · 状态 `已完成`）
- **分类**：D · 探索性算法基准、可证伪假设与统计实验
- **入口文件**：`run_experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方结论**：`成立`

## 项目概述

探索研发项目（M=4093，12 种子，df=11 配对 t 检验）：检验高负载因子 α=0.85 下双重哈希能否较线性探测降低 ≥50% 未命中探测次数，并对比二次探测与拉链法。实测 α=0.85 时线性探测 22.67 次、二次探测 7.37 次、双重哈希 6.65 次（降低 70.7%，t=+15.54）、拉链法 1.85 次；α=0.92 时线性探测飙升至 76.78 次。官方结论：成立。

## 实验结果图表

![实验结果对比图](results_chart.png)

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,104 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员核查：评审员 A/B/C 指出二次探测在素数表长 M 下仅前 (M+1)/2 步互异，原 i < m 回退阈值会重复探测半周期，且右子图 22.67 数值标签靠近顶框。
- **V3**：将二次探测回退阈值修正为 i < (m + 1) // 2 并为右子图增加 1.18× y 轴留白；重跑 12 种子复验（α=0.85 双重哈希降幅 70.7%, t=15.54）并视觉确认图表清晰无遮挡。

## 权威参考参照

- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching (2nd ed.), §6.4 Hashing](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Cormen, T. H. et al. (2022) — Introduction to Algorithms (4th ed.), Ch. 11 Hash Tables, MIT Press](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Guibas, L. J. & Szemerédi, E. (1978) — The Analysis of Double Hashing, JCSS 16(2), 226–274](https://doi.org/10.1016/0022-0000(78)90046-6)
