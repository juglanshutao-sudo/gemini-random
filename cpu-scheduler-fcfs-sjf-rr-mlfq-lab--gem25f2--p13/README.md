# 探索实验：CPU 调度策略 FCFS vs SJF vs RR vs 3 级 MLFQ (`cpu-scheduler-fcfs-sjf-rr-mlfq-lab--gem25f2--p13`)

- **批次**：`20261230-gem-25f2`（槽位 `P13`）
- **类别**：`E` — 探索研发与实证基准实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名
- **官方结论**：`部分成立`

## 简介
12 种子在过载重尾混合负载（75% 交互短作业 + 25% 批处理长作业，ρ≈1.59）下对比 4 种调度器；MLFQ 将 P95 响应时间较 FCFS/SJF 分别削减 94.08%/94.76%，但平均周转时间为先知 SJF 的 2.265×（超过 1.25× 阈值）。官方结论：部分成立。

## V0–V3 迭代与复验记录
- **V0**：完成与历史 384 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：完成可运行原型、自动化自检/数值验证脚本。
- **V2**：接受 3 名独立子智能体只读代码与方法学审查。
- **V3**：根据 3 名独立评审意见明确标注过载到达率 ρ≈1.59 队列工况，坚持未修改靶心，诚实维持「部分成立」。

## 参考资料
- [Corbato, Merwin-Daggett & Daley (1962), An Experimental Time-Sharing System (CTSS MLFQ)](https://dl.acm.org/doi/10.1145/1460833.1460871)
- [Operating Systems: Three Easy Pieces — Scheduling: The Multi-Level Feedback Queue](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-mlfq.pdf)
- [Harchol-Balter (2013), Performance Modeling and Design of Computer Systems](https://www.cambridge.org/core/books/performance-modeling-and-design-of-computer-systems/279F2F7B0B5172E5A9B833E46997F297)
