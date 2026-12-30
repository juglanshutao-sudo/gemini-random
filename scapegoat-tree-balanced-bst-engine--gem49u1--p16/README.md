# Scapegoat Tree（替罪羊树）α-权重平衡二叉搜索树引擎与局部重构基准器

- **项目编号**：`scapegoat-tree-balanced-bst-engine--gem49u1--p16`（批次 `20261231-gem-49u1` · 槽位 `P16`）
- **类别**：E · 核心算法与平衡数据结构引擎
- **入口文件**：`scapegoat_tree.py`
- **当前状态**：已完成（V3） · 独立评审数：1

## 简介
完整实现 Galperin & Rivest（1993）零额外节点平衡因子的 α-权重平衡替罪羊树，支持局部扁平化重建、删除后 max_node_count 全局重建与 3,000 步随机差分对拍。

## V3 评审修复与验证记录
修复缺失 sys 导入并通过 --self-test（α=0.7 顺序插入 N=2000 高度 22 <= 理论界 23，3,000 步随机增删查与 Python dict 零偏差）。

## 权威参照
- [Galperin & Rivest (1993) — Scapegoat Trees (SODA 1993)](https://people.csail.mit.edu/rivest/pubs/GR93.pdf)
- [Open Data Structures — Chapter 8: Scapegoat Trees](https://opendatastructures.org/ods-python/8_Scapegoat_Trees.html)
- [Wikipedia — Scapegoat Tree](https://en.wikipedia.org/wiki/Scapegoat_tree)
