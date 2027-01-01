# 探索研发：可扩展哈希 vs 线性哈希 / 分离链 / 开放寻址页访问权衡基准

- **项目编号**：`P13` / `extendible-hash-vs-linear-hash-chaining-open-lab--gem85h0--p13`
- **所属批次**：`20270101-gem-85h0`（独立工作分支 `batch/20270101-gem-85h0`）
- **类别**：`D`（探索研发）
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方实验结论**：`有条件成立`

## 简介

在 N=4,000 键、统一 8-key 页容量与 12 随机种子下对比 Extendible Hashing、Linear Hashing、Separate Chaining 与 Open Addressing (LP)。在 RAM 常驻目录假设下，EH 将平均与最坏页访问严格封顶在 1.00 页（显著低于 LH 最坏 2.50 页 t=-9.95、SC 2.00 页、OA 3.25 页 t=-17.23），但需付出 3.56x 目录膨胀税（若目录落盘则为 2.00 页 I/O），官方结论：有条件成立。

## 迭代与复验记录（V0–V3）

- **V0**：完成立项登记、历史零重叠查重与最小原型骨架。
- **V1**：实现完整功能并执行自动化自测 / 12 种子可复现实验。
- **V2**：完成 3 名独立评审审查并定位边界缺陷。
- **V3**：采纳 3 名独立评审共同指出的度量口径修复：将 4 种哈希结构统一至 8-key 页/缓存行访问口径，补充全键存在性断言、ExtendibleHash 最大全局深度保护与 Separate-Chaining 配对 t 检验，图表视觉复检 PASS。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## 权威参照

- [Fagin, Nievergelt, Pippenger & Strong (1979) — Extendible Hashing: A Fast Access Method for Dynamic Files (TODS)](https://doi.org/10.1145/320083.320092)
- [Litwin (1980) — Linear Hashing: A New Tool for File and Table Addressing (VLDB)](https://dl.acm.org/doi/10.5555/1286887.1286911)
- [Ramakrishnan & Gehrke — Database Management Systems (Ch. 11: Hash-Based Indexing)](https://pages.cs.wisc.edu/~dbbook/)
