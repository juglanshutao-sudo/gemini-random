# XOR Filter (8-bit) vs Bloom、Cuckoo 与 HashSet 探索实验

- **项目编号**：`xor-filter-vs-bloom-cuckoo-hashset-lab--gem53y5--p12`（P12 / 批次 `20261231-gem-53y5`）
- **分类**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方结论标签**：`有条件成立`

## 项目摘要

在 N=2000 三工况 × 12 种子上对比 Graf & Lemire (2020) 8-bit XOR Filter 与 Bloom-10b/12b、Cuckoo-8 及 HashSet。官方结论：有条件成立（静态 10 b/key 紧预算下 XOR-8 仅 9.864 b/key 实现 0.4104% FPR，显著优于 Bloom-10b 0.8104% [t=-8.906] 与 Cuckoo-8 1.6188% [t=-20.949]；但放宽至 12 b/key 时 Bloom-12b 0.3313% 反超 [t=+2.477]，动态增删工况下 XOR-8 全量重建 58.56 ms 较 Cuckoo-8 原地更新 0.43 ms 慢 135 倍 [t=+23.524]）。

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0—V3）

1. **V0**：完成历史 832 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值实验验证。
3. **V2**：组织 3 名独立只读评审员审查代码、边界条件与统计公平性。
4. **V3**：采纳独立评审员 A/B/C 意见：为全部 6 组 paired_t_df11 补齐 sig_005 字段与 Regime 3 的 XOR8_vs_Bloom10b 检验、改用 sys.getsizeof 实测 HashSet 525.15 b/key、在 XorFilter8 中增加键去重与动态 Cuckoo 插入断言、对齐注释并重跑复验图表。

## 权威参照（≥ 3 项）

- [Graf & Lemire (2020) — Xor Filters: Faster and Smaller Than Bloom and Cuckoo Filters, ACM JEA](https://doi.org/10.1145/3376122)
- [Fan et al. (2014) — Cuckoo Filter: Practically Better Than Bloom, ACM CoNEXT](https://doi.org/10.1145/2674005.2674994)
- [Bloom (1970) — Space/Time Trade-offs in Hash Coding with Allowable Errors, CACM](https://doi.org/10.1145/362686.362692)
