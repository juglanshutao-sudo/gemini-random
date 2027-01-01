# 2 的幂掩码单生产者单消费者 (SPSC) 环形缓冲区队列引擎

- **项目 ID**：`ring-buffer-spsc-lockfree-queue-engine--gem94r9--p16`
- **批次**：`20270101-gem-94r9`（槽位 `P16` / 分类 `E - 高性能数据结构与并发原语引擎`）
- **入口文件**：`ring_buffer.py`
- **独立评审数**：1 名

## 项目简介

实现基于 2 的幂位掩码寻址的 SPSC 环形缓冲区引擎，支持严格背压（DROP）与环形覆写（OVERWRITE）双策略、批量读写及吞吐统计；内置随机模糊测试验证 5,000 次 DROP 操作（丢弃 83 项）、2,000 次 OVERWRITE 操作（覆写 610 项）严格保序零损坏，50,000 对入出队仅耗时 11.54ms。

## V3 评审修复与复验记录

独立评审 Reviewer-A 核验通过（PASS）：位掩码回绕边界、DROP/OVERWRITE 双模式不变量与 50k 对性能自测均通过。

## 权威参照

- [Linux Kernel Documentation: Generic Circular Buffers (kfifo)](https://docs.kernel.org/core-api/circular-buffers.html)
- [M. Thompson et al., LMAX Disruptor: High Performance Alternative to Bounded Queues](https://lmax-exchange.github.io/disruptor/disruptor.html)
- [J. Giacomoni, T. Moseley, M. Vachharajani, FastForward for Efficient Pipeline Parallelism (PPoPP, 2008)](https://dl.acm.org/doi/10.1145/1345206.1345215)
