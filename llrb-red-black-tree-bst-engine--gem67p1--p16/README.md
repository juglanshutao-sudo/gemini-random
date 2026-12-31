# Left-Leaning Red-Black Tree (Sedgewick 2008) 平衡搜索树引擎

- **项目编号**：`llrb-red-black-tree-bst-engine--gem67p1--p16`（20261231-gem-67p1 / P16）
- **分类**：E · 算法引擎与平衡数据结构实现
- **入口文件**：`llrb_tree.py`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目简介

纯 Python 零依赖 Sedgewick(2008) 2-3 左倾红黑树（LLRB）实现，支持 O(log N) 插入、删除（含 move_red_left/right 与 fix_up）、floor/ceiling 前驱后继查询、range_query 范围检索以及完整红黑不变量校验（黑高一致、无右倾红链、无连续红链、子树大小精确）。

## 实测验证指标

- 3,000 步随机增删查/floor/ceiling 模糊测试 + 不变量校验：`PASS`（`final_len=350`）
- 5,000 随机键插入：`21.54 ms`；2,500 键删除：`19.95 ms`

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS_WITH_MINOR：运行 3,000 步随机模糊测试与 5,000 键插入/2,500 键删除不变量校验全过；指出 docstring 提及 ceiling(key) 但类方法尚未实现。
- **V3**：补全 ceiling(key) 方法并在 self_test() 3,000 步随机模糊测试中同步校验 ceiling 与参考集合一致，自测通过（final_len=350, ins5k_ms=21.54, del2.5k_ms=19.95）。

## 权威参考资料

- [Sedgewick, R. (2008) — Left-Leaning Red-Black Trees, Princeton University Technical Report](https://sedgewick.io/wp-content/themes/sedgewick/papers/2008LLRB.pdf)
- [Sedgewick, R. & Wayne, K. (2011) — Algorithms (4th ed.), Addison-Wesley](https://algs4.cs.princeton.edu/33balanced/)
- [Guibas, L. J. & Sedgewick, R. (1978) — A Dichromatic Framework for Balanced Trees, FOCS 1978, 8–21](https://doi.org/10.1109/SFCS.1978.3)
