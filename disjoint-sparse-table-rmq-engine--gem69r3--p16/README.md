# P16 · Disjoint Sparse Table 通用半群 O(1) 区间查询引擎原型

- **项目 ID**：`disjoint-sparse-table-rmq-engine--gem69r3--p16`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：E · 高级数据结构、区间查询与引擎原型
- **入口文件**：`disjoint_sparse_table.py`
- **独立评审人数**：1

## 简介

零依赖纯 Python Disjoint Sparse Table 通用半群区间查询引擎，支持任意结合律（无需幂等律与可交换律）二元运算的 O(N log N) 预处理与严格 O(1) 区间查询，内置 5 类半群（含非交换仿射复合 _affine_compose、区间求和、区间乘积模、GCD、区间最小值）共 3,000 次随机模糊测试全量通过。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：位运算最高有效位层级定位与左右半区前缀/后缀拼接顺序严格保持结合顺序，3,000 次含非交换仿射复合模糊测试零误差通过。
- **V3**：保留经验证的零缺陷实现并补齐项目元数据与自测文档。

## 参考资料

- [CP-Algorithms / E-Maxx — Disjoint Sparse Table for General Associative Queries](https://discuss.codeforces.com/t/disjoint-sparse-table/17404)
- [Bender, M. A. & Farach-Colton, M. (2000) — The LCA Problem Revisited, LATIN 2000, LNCS 1776](https://doi.org/10.1007/10719839_9)
- [Chazelle, B. (1987) — Computing on a Free Tree via Complexity-Preserving Mappings, Algorithmica 2, 337–361](https://doi.org/10.1007/BF01840366)
