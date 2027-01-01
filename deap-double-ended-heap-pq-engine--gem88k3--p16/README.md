# Deap (Carlsson 1987) 双端堆优先队列引擎

- **项目编号**：`deap-double-ended-heap-pq-engine--gem88k3--p16`
- **所属批次**：`20270101-gem-88k3` (`P16`)
- **类别**：E — 科学计算与高性能数据结构引擎
- **入口文件**：`deap.py`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目摘要

纯 Python 零依赖实现 Carlsson (1987) 双端堆（Deap）数据结构，以索引 1 为空虚拟根、左子树最小堆与右子树最大堆对称伙伴映射，支持 O(1) peek_min/peek_max 与 O(log n) insert/pop_min/pop_max。通过 3,000 步随机差分模糊测试（对比有序列表 Oracle 100% 零偏差），5,000 次插入耗时 2.67ms、5,000 次交替弹极值耗时 5.95ms。

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见修正 main() 中冗余的 `--self-test` 条件分支，无参数时运行轻量交互演示，`--self-test` 运行 3,000 步模糊测试与 5k 微基准并复验通过。

## 权威参考（≥3）

- [Carlsson, S. (1987) — The Deap — A Double-Ended Heap to Implement Double-Ended Priority Queues, Information Processing Letters 26(1): 33-36](https://doi.org/10.1016/0020-0190(87)90033-0)
- [Carlsson, S., Chen, J., & Strothotte, T. (1989) — A Note on the Construction of the Data Structure 'Deap', IPL 31(6): 315-317](https://doi.org/10.1016/0020-0190(89)90095-1)
- [Sahni, S. — Data Structures, Algorithms, and Applications in C++ (Double-Ended Priority Queues & Deaps)](https://www.cise.ufl.edu/~sahni/dsaaj/)
