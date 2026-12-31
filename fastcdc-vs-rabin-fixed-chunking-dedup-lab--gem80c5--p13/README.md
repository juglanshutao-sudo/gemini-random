# FastCDC (Gear) vs Rabin CDC / Fixed-1KB / Fixed-4KB 去重切块探索评测

- **项目编号**：`fastcdc-vs-rabin-fixed-chunking-dedup-lab--gem80c5--p13`（批次 `20270101-gem-80c5` / 槽位 `P13`）
- **类别**：Category D | **探索项目**：是 | **真实需求证据**：否 | **独立评审数**：3
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`

## 项目简介
12 种子可复现数据去重切块对照实验，官方结论「有条件成立」：17B 前缀插入时 FastCDC 99.02% / Rabin 98.76% vs Fixed-1K/4K 0.0%（t=779.40）；24 处散点插入时 FastCDC 74.74% vs Fixed-1K 3.71%（t=49.72）；原地覆写零偏移时 Fixed-1K 94.34% 显著反超 FastCDC 91.35%（t=-5.27）。

## 可证伪假设与失败判据
- **研究假设**：假设 H1–H3：在 128 KB 字节流 12 种子版本演化实验中，内容定义切块（FastCDC 与 Rabin CDC）在 17B 前缀插入与 24 处随机散点插入场景下显著避免固定切块的边界偏移崩塌；但在零字节偏移的原地 6×256B 覆写场景下，Fixed-1KB 反超 FastCDC。
- **失败判据**：若 CDC 在前缀/散点插入下未显著优于固定切块，或在原地无偏移覆写下 Fixed-1KB 未显著优于 FastCDC（df=11, t_crit=2.201），则条件成立边界不成立。
- **官方结论**：**有条件成立**

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 3 名评审员）。
- **V3**：三名独立评审（Reviewer-A/B/C）仅提出空序列除零保护与 h1 补充 rabin_vs_fixed1k 检验的微小改进 → V3 已完成补全并重跑验证「有条件成立」，图表视觉复检无重叠。

## 权威参照（≥ 3 项）
- [Xia et al. (2016) — FastCDC: A Fast and Efficient Content-Defined Chunking Approach (USENIX ATC)](https://www.usenix.org/conference/atc16/technical-sessions/presentation/xia)
- [Muthitacharoen et al. (2001) — A Low-Bandwidth Network File System (LBFS / Rabin Chunking, SOSP)](https://pdos.csail.mit.edu/papers/lbfs:sosp01/lbfs.pdf)
- [Restic Backup Documentation — Content Defined Chunking Design](https://restic.readthedocs.io/en/stable/100_references.html)
