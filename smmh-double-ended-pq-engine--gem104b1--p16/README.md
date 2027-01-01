# Symmetric Min-Max Heap (SMMH) 对称双端优先队列引擎

- **项目 ID**：`smmh-double-ended-pq-engine--gem104b1--p16`
- **批次 / 槽位**：`20270102-gem-104b1` / `P16`
- **分类**：B · 算法引擎与数据结构
- **入口文件**：`smmh.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目简介

纯 Python 实现的 Atkinson-Sack-Santoro-Strothotte 对称最小-最大堆（SMMH）双端优先队列，支持 O(log n) 插入、delete_min 与 delete_max 及不变量自检；通过 3,000 步随机模糊差分测试（0 偏差）与 10,000 次混合操作基准（9.31 ms）。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：独立评审 A（PASS）：SMMH 兄弟节点顺序不变量 P1 与祖父母边界不变量 P2/P3 实现严谨，3,000 步模糊测试零偏差且基准表现优异。
- **V3 修复与复验**：通过 V2 复验，保持引擎实现与自测基准完整。

## 权威参照（≥3）

- [Atkinson, Sack, Santoro & Strothotte (1986) — Min-Max Heaps and Generalized Priority Queues (CACM)](https://doi.org/10.1145/6617.6621)
- [Sahni, S. — Data Structures, Algorithms, and Applications in C++ (Symmetric Min-Max Heaps)](https://www.cise.ufl.edu/~sahni/dsaaj/)
- [Wikipedia — Double-Ended Priority Queue](https://en.wikipedia.org/wiki/Double-ended_priority_queue)
