# Duval (1983) 线性时间 O(n) Lyndon 分解与最小循环表示引擎

- **项目编号**：`duval-lyndon-factorization-string-engine--gem106d3--p16`（Batch 106 / `20270102-gem-106d3` / `P16`）
- **类别**：`E` — 经典算法与数据结构引擎
- **入口文件**：`duval_lyndon.py`
- **探索研发项目**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：`V3 已完成`

## 项目概述

纯 Python O(n) 时间 O(1) 额外空间实现 Duval (1983) Chen-Fox-Lyndon 唯一非递增分解、Booth 等价最小循环移位（Minimal Cyclic Rotation）与扩展 Lyndon 数组构造，通过 1,500 组随机串与 100K 长串压力自测（100K 分解 7.95 ms）。

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：独立评审 A（PASS）确认 Duval 三指针不变式、非递增字典序断言与最小循环表示等价性均经过严格模糊测试验证。
4. **V3（修复与复验）**：复跑 `--self-test` 全量通过：fuzz=1500、big100k_factors=10、fac_100k_ms=7.95、rot_20k_ms=3.52。

## 权威参照（≥3）

- [Duval, J.-P. (1983) — Factorizing Words over an Ordered Alphabet (Journal of Algorithms)](https://doi.org/10.1016/0196-6774(83)90017-2)
- [CP-Algorithms — Lyndon Factorization (Duval's Algorithm)](https://cp-algorithms.com/string/lyndon_factorization.html)
- [Lothaire, M. — Combinatorics on Words (Chapter 5: Lyndon Words)](https://www-igm.univ-mlv.fr/~berstel/Lothaire/)
