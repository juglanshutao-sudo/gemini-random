# BK-Tree（Burkhard-Keller 树）度量空间编辑距离模糊检索引擎与基准器

- **项目编号**：`bk-tree-fuzzy-edit-search-engine--gem47s8--p16`（Batch `20261231-gem-47s8` · P16）
- **类别**：E — 经典度量空间数据结构与性能基准引擎
- **入口文件**：`bk_tree.py`
- **独立评审**：1 名独立子智能体只读评审（V2 → V3 闭环修复）

## 项目简介

实现满足三角不等式的精确 Levenshtein 度量与 BK-Tree [d-k, d+k] 剪枝检索，附暴力扫描 100% 一致性校验与剪枝加速基准（n=1500, k=1 剪枝 83.23%、加速 6.67×）。

## V3 迭代与评审修复

独立评审 PASS；V3 补充 max_dist < 0 提前返回 ([], 0) 优化并复验空树、重复词、空串与 Unicode 边界全部通过。

## 权威参照

- [W. A. Burkhard & R. M. Keller, Some Approaches to Best-Match File Searching (CACM, 1973)](https://dl.acm.org/doi/10.1145/362003.362025)
- [Wikipedia: BK-tree](https://en.wikipedia.org/wiki/BK-tree)
- [V. I. Levenshtein, Binary Codes Capable of Correcting Deletions, Insertions, and Reversals (1966)](https://nymity.ch/sybilhunting/pdf/Levenshtein1966a.pdf)
