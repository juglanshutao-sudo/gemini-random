# Observed-Remove Set (OR-Set) 无冲突复制数据类型 (CRDT) 分布式状态同步引擎

- **项目编号**：`or-set-crdt-distributed-state-engine--gem96t2--p16`
- **所属批次**：`20270101-gem-96t2` (`gem96t2` · `P16`)
- **类别**：`E` — 分布式状态同步与数据结构引擎
- **入口文件**：`or_set.py`
- **阶段与状态**：`V3` · `已完成`
- **独立评审人数**：`1` 名

## 项目概述

遵循 Shapiro et al. (2011) 规范的零依赖 Add-Wins Observed-Remove Set (OR-Set) CRDT 引擎：为每次添加分配唯一点标签 (replica_id, seq)，同时支持全状态 merge 与增量 delta_add/delta_remove/merge_delta 同步，并通过 3,000 步 4 副本分区模糊测试与内部状态全量结合半格律（交换律、结合律、幂等律）验证。

## V0–V3 迭代记录

- **V0**：完成全历史 1,520 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验并生成初始图表。
- **V2**：组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与实验统计严谨性。
- **V3**：响应独立评审 Reviewer-B（REVISE_REQUIRED）：补全 delta_add/delta_remove/merge_delta 增量同步接口、将半格律验证升级为 (adds, tombstones) 完整内部状态等价断言并修复 CLI --self-test 开关逻辑，3,000 步模糊测试与 4,000 次操作微基准（2.40 ms）全部通过。

## 真实权威参照

- [M. Shapiro, N. Preguiça, C. Baquero & M. Zawirski (2011), Conflict-Free Replicated Data Types (SSS 2011)](https://link.springer.com/chapter/10.1007/978-3-642-24550-3_29)
- [P. S. Almeida, A. Shoker & C. Baquero (2018), Delta State Replicated Data Types (JPDC)](https://www.sciencedirect.com/science/article/pii/S0743731517303337)
- [Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, Ch. 5 Replication)](https://dataintensive.net/)
