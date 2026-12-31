# 纯 Python 零依赖 2-3 平衡多路搜索树引擎（含全不变量校验与模糊测试）

- **项目编号**：`two-three-balanced-tree-engine--gem57c9--p16`（批次 `20261231-gem-57c9` · 槽位 `P16`）
- **分类**：E · 零依赖算法引擎与数据结构内核
- **阶段与状态**：`V3` · 已完成
- **独立评审**：1 名独立只读子智能体评审完成

## 简介

纯 Python 实现的经典 2-3 平衡搜索树引擎，完整支持插入分裂、删除借键/合并、范围查询与实时结构不变量验证（叶同深、严格有序、2/3 节点度数约束），通过 3,000 步随机插删模糊测试与 2,000 键插删性能基准（ins=5.09 ms, del=4.84 ms）。

## 核心说明与复现

- 运行自测与基准：`python3 two_three_tree.py --self-test`（实测 `fuzz=3000, final_size=258, height=7, ins_2000_ms=5.09, del_2000_ms=4.84`）。

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 1 名独立只读评审员审阅。
- **V3**：独立评审员 A 给出 PASS，确认 2-3 树分裂/合并与叶同深不变量校验完整，3,000 步模糊测试与 2,000 键性能基准复跑全通过。

## 参考资料

- [Aho, A. V., Hopcroft, J. E. & Ullman, J. D. (1974) — The Design and Analysis of Computer Algorithms (2-3 Trees)](https://en.wikipedia.org/wiki/2%E2%80%933_tree)
- [Sedgewick, R. & Wayne, K. (2011) — Algorithms (4th ed.), Section 3.3 Balanced Search Trees](https://algs4.cs.princeton.edu/33balanced/)
- [Bayer, R. & McCreight, E. (1972) — Organization and Maintenance of Large Ordered Indexes, Acta Informatica 1(3)](https://doi.org/10.1007/BF00288683)
