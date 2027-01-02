# Hybrid Logical Clock (HLC) 分布式因果时钟引擎与漂移保护验证器

- **项目编号**：`hybrid-logical-clock-hlc-distributed-engine--gem108f5--p16`
- **所属批次**：`20270102-gem-108f5`（P16 / 分布式系统与算法引擎）
- **入口文件**：`hlc_engine.py`
- **当前阶段**：`V3`（已完成 · 1 名独立评审）

## 项目简介

基于 Kulkarni 等 (2014) 论文实现的零依赖 Hybrid Logical Clock 分布式因果时钟引擎，支持本地事件/发送/接收单调递进、64-bit 紧凑时间戳编解码、物理时钟回拨免疫与 max_drift_ms 漂移越界保护，内置 3,000 步随机网络拓扑因果偏序自测。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：1 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用独立评审修复：在本地时钟步进分支中补充 self.l - pt > max_drift_ms 漂移守卫及逻辑计数器 c >= 1_000_000 溢出保护，复验 3,000 步因果偏序自测通过。

## 权威参照

- [Kulkarni, Demirbas, Madeppa, Avva & Leone (2014): Logical Physical Clocks and Consistent Snapshots in Globally Distributed Databases (OPODIS)](https://cse.buffalo.edu/tech-reports/2014-04.pdf)
- [CockroachDB Engineering: Living Without Atomic Clocks (HLC in Production)](https://www.cockroachlabs.com/blog/living-without-atomic-clocks/)
- [Lamport (1978): Time, Clocks, and the Ordering of Events in a Distributed System (CACM)](https://doi.org/10.1145/359545.359563)
