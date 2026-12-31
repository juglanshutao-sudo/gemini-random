# Ternary Search Tree 三叉搜索树前缀检索、通配符与汉明近邻引擎

- **项目编号**：`P16` (`ternary-search-tree-prefix-engine--gem66n9--p16`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`tst_engine.py`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

基于 Bentley & Sedgewick (1997) 的零依赖纯 Python 三叉搜索树（TST）键控前缀引擎，支持 O(L + log N) 精确读写、字典序前缀枚举、最长前缀匹配、单字符通配符 '.' 检索、汉明距离近邻搜索及惰性剪枝删除，内置 --self-test 全覆盖自测。

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：独立评审员 A 评 PASS：实测 run_self_tests() 与空查询、重复覆盖、根节点删空、前缀键删除、缺失键删除等 9 项边界测试 100% 通过。
- **V3**：复跑 tst_engine.py --self-test 确认 size=8, prefix_sh=5, wildcard=['shore'], near=['shell'] 全部通过。

## 权威参照（≥3）

- [Bentley, J. L. & Sedgewick, R. (1997) — Fast Algorithms for Sorting and Searching Strings, SODA 1997, 360–369](https://www.cs.princeton.edu/~rs/strings/)
- [Sedgewick, R. & Wayne, K. (2011) — Algorithms (4th ed.), Section 5.2 Tries & Ternary Search Tries, Addison-Wesley](https://algs4.cs.princeton.edu/52trie/)
- [CPython Reference — Built-in Data Structures & Memory Model](https://docs.python.org/3/library/index.html)
