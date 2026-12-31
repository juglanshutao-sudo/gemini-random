# Fibonacci (Zeckendorf) vs Elias-Gamma、Elias-Delta 与 LEB128 Varint 整数通用编码探索实验

- **项目编号**：`fibonacci-zeckendorf-vs-elias-varint-lab--gem57c9--p11`（批次 `20261231-gem-57c9` · 槽位 `P11`）
- **分类**：D · 探索研发与多基线统计基准实验
- **阶段与状态**：`V3` · 已完成
- **独立评审**：3 名独立只读子智能体评审完成
- **官方结论标签**：`部分成立`

## 简介

在 3 类分布（Zipf-1.5 截断连续 Pareto 近似、Geometric p=0.05、LogUniform-1e6）× N=12,000 × 12 种子（5701..5712）上对比 Fibonacci、Elias-Gamma、Elias-Delta 与 LEB128-Varint（100% 无损编解码校验）。官方结论：部分成立（H1/H2 在 Zipf-1.5 [5.3324 vs Gamma 5.7669 / Varint 8.7068] 与 Geometric [6.5185 vs Gamma 7.4236 / Varint 8.0103] 显著成立；但 H3 在 LogUniform-1e6 上被证伪：Fibonacci 15.5837 bpi 反而显著优于 Elias-Delta 15.9433 bpi [t=-134.998]，且与 LEB128-Varint 15.5726 bpi 统计持平 [t=1.116]）。

## 核心说明与复现

- 官方结论：**部分成立**（`N=12,000`, 12 种子 `5701..5712`, `df=11, t_crit=2.201`）。
- 关键实测（均值 bpi）：
  - `Zipf-1.5`（截断连续 Pareto 近似）：Fibonacci `5.3324` < Elias-Delta `5.6819` < Elias-Gamma `5.7669` < LEB128-Varint `8.7068`。
  - `Geometric-p0.05`：Fibonacci `6.5185` < Elias-Gamma `7.4236` < Elias-Delta `7.5101` < LEB128-Varint `8.0103`。
  - `LogUniform-1e6`（H3 证伪）：Fibonacci `15.5837` 显著优于 Elias-Delta `15.9433`（`t=-134.998`），与 LEB128-Varint `15.5726` 统计持平（`t=1.116`）。
- 复现命令：`python3 experiment.py`

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 3 名独立只读评审员审阅。
- **V3**：采纳独立评审员 A/B/C 意见：将 `fib_encode_int` 与 `fib_decode_stream` 的 `FIBS` 表升级为按需动态扩展以支持任意大整数；在文档中透明披露 `Zipf-1.5` 工况采用截断连续 Pareto 近似且 `LogUniform-1e6` 实测证伪 H3；复跑 12 种子并目视确认图表清晰无遮挡。

## 参考资料

- [Fraenkel, A. S. & Klein, S. T. (1996) — Robust universal complete codes for transmission and compression, Discrete Applied Mathematics 64(1)](https://doi.org/10.1016/0166-218X(93)00116-H)
- [Elias, P. (1975) — Universal codeword sets and representations of the integers, IEEE Transactions on Information Theory 21(2)](https://doi.org/10.1109/TIT.1975.1055349)
- [DWARF Debugging Information Format Standard — LEB128 Variable-Length Integers](https://dwarfstd.org/doc/DWARF5.pdf)
