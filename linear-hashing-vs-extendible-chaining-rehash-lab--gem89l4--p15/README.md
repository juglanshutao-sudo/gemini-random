# Litwin 线性哈希 (Linear Hashing) vs 可扩展哈希与 2× 链式全局扩容对照实验

- **项目编号**：`linear-hashing-vs-extendible-chaining-rehash-lab--gem89l4--p15`（Batch `20270101-gem-89l4` / 槽位 `P15`）
- **类别**：D — 探索研发与对照基准实验室
- **当前阶段**：`V3`（已完成，独立评审：3 名）
- **入口文件**：`experiment.py`

## 概述
12 种子动态哈希表尾延迟与探查次数对照实验（N=10,000 去重键，桶容量 B=8，关闭 GC 干扰，df=11, t_crit=2.201）：Linear Hashing 将单次最坏扩容尖峰从 2× Stop-the-World 链式扩容的 651.45 µs 降至 17.47 µs（削减 97.32%，t=20.03），但 P99.9 延迟仅降低 27.19%（7.3 vs 10.03 µs，未达 ≥70% 门槛），且顺序轮转分裂导致的溢出链使平均查找探查次数较 Extendible Hashing 高出 +30.73%（4.636 vs 3.546，超过 +15% 上限，t=49.17）。官方结论：已否证。

## 探索研发结论与图表
- **官方结论标签**：`已否证`
- **实验方法**：12 独立随机种子（`101..112`），双侧配对 t 检验（`df=11, t_crit=2.201`），完整原始聚合数据见 `results.json`。
- **对比图表**：见同目录 `benchmark_plot.png`（已通过视觉核验，无文字重叠或截断）。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 3 名独立只读子智能体评审。
- **V3**：根据 3 名独立评审意见，使用 rng.sample 消除重复键避免 Extendible Hashing 无限分裂风险，将目录分裂更新优化为 1<<ld 步长遍历，补充 Linear vs Extendible 探查次数配对 t 检验并重跑 12 种子实验。

## 参考资料
- [Litwin, W. (1980) — Linear Hashing: A New Tool for File and Table Addressing, VLDB 1980: 212-223](https://dl.acm.org/doi/10.5555/1286887.1286911)
- [Fagin, R., Nievergelt, J., Pippenger, N. & Strong, H. R. (1979) — Extendible Hashing—A Fast Access Method for Dynamic Files, ACM TODS 4(3): 315-344](https://doi.org/10.1145/320083.320092)
- [Ramakrishnan, R. & Gehrke, J. (2003) — Database Management Systems (3rd Ed., Chapter 11: Hash-Based Indexing)](https://pages.cs.wisc.edu/~dbbook/)
