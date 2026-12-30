# 二项堆 (Binomial Heap) O(log n) 可合并优先队列引擎

- **项目 ID**：`binomial-heap-meldable-pq-engine--gem21b8--p16`
- **所属批次**：`20261230-gem-21b8`（槽位 `P16`）
- **分类**：D — 算法数据结构与工程引擎
- **定位与评审**：标准独立研发项目（1 名独立评审）
- **入口文件**：`binomial_heap.py`

## 项目简介

纯 Python 指针式最小二项堆可合并优先队列引擎，完整实现 O(log n) meld/insert/extract_min/decrease_key/delete 操作与严格结构不变量断言（二项树阶数递增、节点数 2^k 及最小堆序）。

## 运行与验证

运行 `python3 binomial_heap.py --self-test` 执行 1,200 次操作与二项树不变量自测。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2 执行 10,000 次随机操作压力测试（含 insert/extract_min/meld/decrease_key/delete 与不可比较 payload 边界），全程与 heapq 精确一致且所有二项树不变量 100% 通过。
- **V3**：保持经 10,000 次压测验证零缺陷的二项堆引擎与 --self-test（1,200 次全不变量校验 PASS），完成元数据与目录归档。

## 权威参照

- [Jean Vuillemin (1978) — A Data Structure for Manipulating Priority Queues (CACM)](https://dl.acm.org/doi/10.1145/359460.359478)
- [Cormen et al. (CLRS, 2nd Ed.) — Chapter 19: Binomial Heaps](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Chris Okasaki (1998) — Purely Functional Data Structures (Binomial Heaps)](https://www.cambridge.org/core/books/purely-functional-data-structures/0409255DA1B4803318541195555B4115)
