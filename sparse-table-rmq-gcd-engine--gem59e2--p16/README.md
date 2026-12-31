# 静态区间幂等查询 Sparse Table (RMQ / GCD / Bitwise) O(1) 引擎

- **项目 ID**：`sparse-table-rmq-gcd-engine--gem59e2--p16`
- **所属批次**：`20261231-gem-59e2`（P16）
- **分类**：E · 混沌动力系统、数值积分与数据结构引擎
- **入口文件**：`sparse_table.py`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

零依赖泛型 Python Sparse Table 引擎，支持任意幂等结合律操作（min / max / gcd / bitwise AND / bitwise OR）的 O(n log n) 预处理与 O(1) 无分支静态区间查询，内置 3,000 次跨 5 种算子暴力对照模糊测试与 50,000 次查询基准（构建 4096 元素 3.43 ms、50k 查询 10.28 ms）。

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：独立评审员 A 审核 PASS：运行 `--self-test` 确认 5 种幂等算子 3,000 次随机区间对照零误差，空区间与越界输入正确抛出 `ValueError`/`IndexError`。
- **V3**：复跑 `--self-test` 确认 3,000 次跨算子模糊测试与性能基准全部通过（build_4096_ms=3.43, query_50k_ms=10.28）。

## 权威参照（≥ 3 项）

- [Bender, M. A. & Farach-Colton, M. (2000) — The LCA Problem Revisited, LATIN 2000 (LNCS 1776)](https://link.springer.com/chapter/10.1007/10719839_9)
- [CP-Algorithms — Sparse Table (Static Range Queries in O(1))](https://cp-algorithms.com/data_structures/sparse-table.html)
- [Fischer, J. & Heun, V. (2006) — Theoretical and Practical Improvements on the RMQ-Problem, CPM 2006](https://link.springer.com/chapter/10.1007/11780441_5)
