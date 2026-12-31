# Cartesian Tree 笛卡尔树线性构造与 Euler Tour + Sparse Table O(1) RMQ 引擎

- **项目编号**: `cartesian-tree-rmq-lca-engine--gem68q2--p16`（批次 `20261231-gem-68q2` · 槽位 `P16`）
- **类别**: B · 逻辑谜题、唯一解验证与数据结构算法引擎
- **入口文件**: `cartesian_tree.py`
- **探索研发**: 否
- **真实需求证据**: 否
- **独立评审人数**: 1 名（真实独立子智能体代码与数据核验）

## 项目简介

零依赖 Python 笛卡尔树（单调栈 O(n) 构造）与 Euler Tour + Sparse Table O(1) LCA/RMQ 归约引擎，内置 3,000 次随机差分模糊测试（对比暴力最小值全匹配）及 50,000 元素线性建树微基准（~35–40 ms）。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 独立评审员 A 评 PASS：核验单调栈线性建树、中序遍历还原原数组、最小堆性质、3,000 次随机 RMQ 差分测试及 50k 节点性能基准全部通过。
- **V3**: 复跑 cartesian_tree.py --self-test（fuzz_rmq=3000, build_50k_ms=39.75），补齐项目文档与元数据。

## 权威参考资料

- [Vuillemin, J. (1980) — A Unifying Look at Data Structures, Communications of the ACM 23(4), 229–239](https://doi.org/10.1145/358841.358852)
- [Bender, M. A. & Farach-Colton, M. (2000) — The LCA Problem Revisited, LATIN 2000, LNCS 1776, 88–94](https://doi.org/10.1007/10719839_9)
- [CP-Algorithms — Cartesian Tree & RMQ via LCA](https://cp-algorithms.com/graph/rmq_linear.html)
