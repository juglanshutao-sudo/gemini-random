# Sleator-Tarjan Link-Cut Tree (动态森林 Splay 树) 零依赖引擎

- **项目编号**: `link-cut-splay-tree-engine--gem79b4--p16`
- **所属批次**: `20270101-gem-79b4` (`P16`, 类别 `F`)
- **探索研发**: 否 | **真实需求证据**: 否 | **独立评审数**: 1

## 项目简介
零依赖纯 Python Sleator-Tarjan Link-Cut Tree 动态森林引擎，支持 O(log n) 均摊 access / make_root / link / cut / connected / path_sum 路径聚合，并通过 2,000 步随机差分模糊测试（对比邻接表 BFS 预言机 0 偏差）与 3,500 次操作性能基准（16.06 ms）。

## 验证与运行方式
- 入口文件: `link_cut_tree.py`
- 验证命令: `python3 link_cut_tree.py --self-test`

## V2 独立评审与 V3 修复复验
Reviewer-A 审阅结论 PASS：Splay 懒翻转下推、非根路径父指针维护与 2,000 步差分模糊测试完全正确。

## 权威参照
- [Sleator & Tarjan (1983) — A Data Structure for Dynamic Trees (JCSS)](https://www.sciencedirect.com/science/article/pii/0022000083900065)
- [Wikipedia — Link/Cut Tree](https://en.wikipedia.org/wiki/Link/cut_tree)
- [CP-Algorithms / MIT 6.851 Advanced Data Structures — Dynamic Trees](https://courses.csail.mit.edu/6.851/)
