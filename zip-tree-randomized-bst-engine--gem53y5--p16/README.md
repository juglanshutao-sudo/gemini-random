# Zip Tree 随机化平衡二叉搜索树引擎 (Tarjan-Levy-Timmel 2019)

- **项目编号**：`zip-tree-randomized-bst-engine--gem53y5--p16`（P16 / 批次 `20261231-gem-53y5`）
- **分类**：E · 随机化数据结构与高性能算法引擎
- **入口文件**：`zip_tree.py`
- **独立评审数**：1

## 项目摘要

纯 Python 完整实现 Tarjan-Levy-Timmel (2019) Zip Tree（unzip/zip、几何秩严格堆序 left.rank < node.rank 且 right.rank <= node.rank），通过 3,000 步差分模糊测试与 2,000 顺序键压测（树高 33，插入 3.10 ms）。

## 迭代记录（V0—V3）

1. **V0**：完成历史 832 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值实验验证。
3. **V2**：组织 1 名独立只读评审员审查代码、边界条件与统计公平性。
4. **V3**：独立评审员 A 确认 unzip/zip 与插入停止条件严格维护所有 BST 与秩不变量，完成 V3 验收归档。

## 权威参照（≥ 3 项）

- [Tarjan, Levy & Timmel (2019) — Zip Trees, WADS 2019 (arXiv:1806.06726)](https://arxiv.org/abs/1806.06726)
- [Pugh (1990) — Skip Lists: A Probabilistic Alternative to Balanced Trees, CACM](https://doi.org/10.1145/78973.78977)
- [Seidel & Aragon (1996) — Randomized Search Trees (Treaps), Algorithmica](https://doi.org/10.1007/BF01940876)
