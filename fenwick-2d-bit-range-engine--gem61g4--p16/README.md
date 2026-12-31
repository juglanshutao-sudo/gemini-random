# Fenwick 2D Binary Indexed Tree 二维树状数组单点更新与子矩阵求和引擎

- **项目编号**：`fenwick-2d-bit-range-engine--gem61g4--p16`（批次 `20261231-gem-61g4` · 槽位 `P16`）
- **分类**：E · 高性能算法与数据结构微引擎
- **入口文件**：`fenwick_2d.py`
- **独立评审数**：1
- **当前阶段**：V3（已完成）
## 项目概述

零依赖二维 Fenwick 树（Binary Indexed Tree）微引擎，支持 O(log R · log C) 单点增量/赋值更新与 O(log R · log C) 二维容斥子矩阵求和，内置 3,000 步随机模糊测试（0 误差）与 64×64 网格 10,000 次混合操作基准（~10.2 ms）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：独立评审员 A 评定 PASS_WITH_FIXES：3,000 步模糊测试全部通过，但发现 `prefix_sum` 先判断 `r < 0 or c < 0` 导致 `prefix_sum(-1, 99)` 静默返回 0 而未抛出 `IndexError`，且 CLI 未检查 `args.self_test` 标志。
- **V3**：调整 `prefix_sum` 上界越界检查置于负索引短路之前（回归测试确认 `prefix_sum(-1, 99)` 正确抛出 `IndexError`），并修复 CLI 严格响应 `--self-test`，3,000 步模糊测试 0 误差通过。

## 权威参考资料

- [Fenwick, P. M. (1994) — A New Data Structure for Cumulative Frequency Tables, Software: Practice and Experience 24(3):327–336](https://onlinelibrary.wiley.com/doi/10.1002/spe.4380240306)
- [CP-Algorithms — Fenwick Tree (2D Binary Indexed Tree)](https://cp-algorithms.com/data_structures/fenwick.html)
- [Mishra, P. (2013) — A New Algorithm for Updating and Querying Sub-Arrays of Multidimensional Arrays](https://arxiv.org/abs/1311.6093)
