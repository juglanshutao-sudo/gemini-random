# Fibonacci 通用编码 vs Elias Gamma/Delta/LEB128 12 种子探索实验

- **项目编号**：`fibonacci-coding-vs-elias-varint-lab--gem62h5--p13`（批次 `20261231-gem-62h5` · 槽位 `P13`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **探索研发**：是 ｜ **真实需求证据**：否 ｜ **独立评审数**：3
- **官方结论**：`部分成立`

## 项目摘要

在 12 种子 Pareto 重尾（α=1.35）与大均匀分布（[10^4, 10^6]）上对比自同步 Fibonacci 编码与 Elias Gamma、Elias Delta、LEB128 的平均位宽（bpi）。Pareto 工况 Fibonacci 为 2.86 bpi，显著优于 LEB128（8.01 bpi, -64.2%, t=890.4963），但略逊于 Gamma（2.30）与 Delta（2.56, t=-65.5972）；大均匀工况 Fibonacci 为 27.92 bpi，优于 Gamma（37.05）但逊于 Delta（26.98, t=421.3229）与 LEB128（23.94）。官方结论：部分成立。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）审核：评审员 C 评 PASS（逐比特复现 12 种子结果与配对 t 检验，图表无重叠），评审员 A/B 均评 PASS_WITH_MINOR，建议在 fib_encode 中动态扩展 FIBS 表以支持任意大整数编码。
- **V3**：V3 已在 fib_encode 中加入 while FIBS[-1] <= n 动态扩展逻辑，复跑 experiment.py 保持原实验统计完全一致，并新增 n=10^12+7 大整数编解码往返验证通过。

## 权威参照

- [Fraenkel, A. S. & Klein, S. T. (1996) — Robust universal complete codes for transmission and compression, Discrete Applied Mathematics 64(1):31–55](https://www.sciencedirect.com/science/article/pii/0166218X9300116H)
- [Elias, P. (1975) — Universal Codeword Sets and Representations of the Integers, IEEE Trans. Info. Theory 21(2):194–203](https://ieeexplore.ieee.org/document/1055349)
- [Salomon, D. (2007) — Variable-Length Codes for Data Compression, Springer](https://link.springer.com/book/10.1007/978-1-84628-959-0)
