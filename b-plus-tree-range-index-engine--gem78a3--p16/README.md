# B+ 树 (B+ Tree) 顺序叶链表与范围扫描索引引擎

- **项目编号**：`b-plus-tree-range-index-engine--gem78a3--p16`
- **所属批次**：`20270101-gem-78a3`（P16）
- **类别**：F · 核心数据结构与存储引擎算法
- **当前阶段**：V3（已完成）
- **独立评审人数**：1

## 项目简介

纯 Python 实现的数据库级 B+ 树索引引擎（bplus_tree.py），支持节点分裂、删除借位与合并、有序叶链表顺序范围扫描（range_query）及全结构不变量审计（键有序性、叶深度一致、父子指针与叶链表双向一致），通过 3,000 步随机插入/删除/范围查询模糊测试（971 唯一键，5K 构建 4.30ms，200×100 范围扫描 2.12ms）。

## V3 评审修复与复验记录

独立评审通过并复跑 `bplus_tree.py`：3,000 步模糊测试与全部树不变量校验 PASS，5,000 键构建 4.30ms，200×100 范围扫描 2.12ms。

## 权威参照

- [Comer, D. (1979) The Ubiquitous B-Tree — ACM Computing Surveys](https://dl.acm.org/doi/10.1145/356770.356776)
- [Silberschatz, A. et al. — Database System Concepts (Ch. 14 Indexing)](https://www.db-book.com/)
- [SQLite B-Tree File Format Specification](https://www.sqlite.org/fileformat2.html#b_tree_pages)
