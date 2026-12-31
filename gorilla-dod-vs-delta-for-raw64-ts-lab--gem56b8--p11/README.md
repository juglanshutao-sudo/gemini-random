# Gorilla Delta-of-Delta vs Delta Varint、Frame-of-Reference 与 Raw-64 时间戳压缩探索实验

- **项目 ID**：`gorilla-dod-vs-delta-for-raw64-ts-lab--gem56b8--p11`
- **批次号**：`20261231-gem-56b8`（槽位 `P11`）
- **分类**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **状态**：已完成（V3，独立评审 3 份）

## 项目摘要

在 3 类 6,000 监控时间戳工况 × 12 种子上对比 Facebook Gorilla DoD、有符号 Zigzag Delta Varint、Frame-of-Reference (FoR) 与 Raw-64（100% 无损往返校验）。官方结论：有条件成立（低抖动周期采样上 Gorilla 仅 4.26 bpt 显著优于 Varint 8.01 bpt [t=-311.29] 与 FoR 11.09 bpt；高熵大随机间隔上 Gorilla 膨胀至 28.41 bpt，显著劣于 Varint 17.40 bpt [t=+340.72] 与 FoR 20.08 bpt；突发泊松到达中 Gorilla 10.04 bpt 仍小幅优于有符号 Zigzag Varint 10.78 bpt [t=-49.93]，H2 未成立）。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`
- **复现命令**：`python3 experiment.py`（生成 `results.json` 与 `benchmark_plot.png`）

## V0–V3 迭代记录

- **V0**：完成历史 880 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 3 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 A/B/C 意见：为 encode_gorilla_dod 补齐 32 位 Zigzag 溢出异常护栏与 uint64 非负时间戳校验，透明披露 Delta Varint 采用有符号 Zigzag 编码对单调正间隔的影响，复跑 12 种子完全复现。

## 权威参照（≥ 3 项）

- [Pelkonen, T. et al. (2015) — Gorilla: A Fast, Scalable, In-Memory Time Series Database, PVLDB 8(12)](https://doi.org/10.14778/2824032.2824078)
- [Lemire, D. & Boytsov, L. (2015) — Decoding Billions of Integers per Second Through Vectorization, Software: Practice and Experience 45(1)](https://doi.org/10.1002/spe.2203)
- [Goldstein, J., Ramakrishnan, R. & Shaft, U. (1998) — Compressing Relations and Indexes (Frame-of-Reference), IEEE ICDE](https://doi.org/10.1109/ICDE.1998.655800)
