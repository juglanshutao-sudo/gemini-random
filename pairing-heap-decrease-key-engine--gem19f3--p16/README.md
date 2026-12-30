# Pairing Heap 配对堆（Two-Pass Merge + Decrease-Key + Meld）核心引擎

- **项目 ID**：`pairing-heap-decrease-key-engine--gem19f3--p16`
- **所属批次**：`20261230-gem-19f3`（槽位 `P16`）
- **类别**：`G` — 核心数据结构与算法引擎
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

纯 Python 零依赖 Fredman-Sedgewick-Sleator-Tarjan (1986) 配对堆引擎，完整实现两遍归并、O(1) 摊还 Insert/Meld、Decrease-Key、任意节点 Delete、O(1) 句柄归属/存活并查集守卫与堆不变式校验。

## 使用与验证

运行 `python3 pairing_heap.py --self-test` 执行增删、Decrease-Key、Meld、句柄安全拦截与不变式回归测试。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2（MAJOR）：核心指针、两遍归并、重复键与 Meld 压力测试全通过，但 decrease_key 缺少句柄存活与归属校验（传入已弹出句柄或外部堆句柄会静默破坏 size 与堆结构），且缺少 delete(node) API。
- **V3**：引入 O(1) 并查集归属令牌 _OwnerToken 与 _alive 标记，在 decrease_key/delete 严格拦截已弹出与跨堆句柄（抛出 ValueError），补齐 delete(node) 与 __bool__，--self-test PASS（items=700, total_merges=8048, ownership_and_delete_verified=true）。

## 权威参照（≥3）

- [Fredman, Sedgewick, Sleator & Tarjan (1986) — The Pairing Heap: A New Form of Self-Adjusting Heap (Algorithmica)](https://link.springer.com/article/10.1007/BF01840439)
- [S. Pettie (2005) — Towards a Final Analysis of Pairing Heaps (FOCS)](https://ieeexplore.ieee.org/document/1530713)
- [Boost.Heap / Pairing Heap Implementation Reference](https://www.boost.org/doc/libs/release/doc/html/heap/data_structures.html)
