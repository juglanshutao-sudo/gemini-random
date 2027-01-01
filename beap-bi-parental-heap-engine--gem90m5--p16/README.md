# 双亲堆 (Beap / Bi-Parental Heap) 原地隐式优先队列与 O(√n) 精确检索发动机

- **项目编号**：`beap-bi-parental-heap-engine--gem90m5--p16`（批次 `20270101-gem-90m5` · 槽位 `P16`）
- **分类**：F · 算法/数据结构引擎
- **配额标签**：常规工程/研究项目
- **入口文件**：`beap.py`
- **当前状态**：已完成（V3，独立评审 1 次）

## 简介

忠实实现 Munro & Suwanda (1980) 原地隐式双亲堆（Beap），在单数组内实现 O(√n) 插入、删除堆顶与鞍点阶梯精确查找 contains(x)（无辅助索引表），经 3,000 步随机差分模糊测试与 2,000 元素基准验证。

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 1 份独立评审核查。
- **V3**：独立评审直接 PASS；复验 beap.py 3,000 步差分模糊测试与全部堆序不变量断言零错误。

## 权威参照

- [J. I. Munro & H. Suwanda, Implicit Data Structures for Fast Search and Update (JCSS 1980)](https://www.sciencedirect.com/science/article/pii/0022000080900379)
- [Wikipedia — Beap (Bi-parental Heap)](https://en.wikipedia.org/wiki/Beap)
- [D. E. Knuth, The Art of Computer Programming, Vol. 3: Sorting and Searching](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
