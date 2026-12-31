# 单调次模最大化设施选址四算法基准台 (Standard Greedy vs CELF Lazy vs Stochastic Greedy vs Random)

- **批次 / 槽位**：`20270101-g42c` / `P04`
- **类别**：`F`（探索研发：`True`，真实需求：`False`）
- **入口**：`src/benchmark.py`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

基于多聚类 RBF 相似核的设施选址次模目标，在单线程与 5 种子下系统对比标准贪心、CELF 惰性优先队列加速、随机子采样贪心（ε=0.05）与随机基线的边际增益预言机调用次数、耗时扩展与近似质量比。

## 核心机制与 V2 实测结果

V2 修复了 k>n 越界静默污染（standard_greedy 追加 -1）、CELF 在 k=0 浪费 n 次评估及 eps=0 除零异常，并在 n_scale 与 k_scale 双扫描中均强制断言 CELF 与 Standard Greedy 目标值严格一致（1.00000）；实测 N=420, k=15 下 CELF 仅 2.1832 ms [2.1240, 2.2729]（975 次调用），较 Standard Greedy 14.0735 ms（6195 次调用）提速 6.45×；N=240, k=40 下 Stochastic (ε=0.05) 以恒定 720 次调用（1.7436 ms）进一步超越 CELF（808 次, 2.3530 ms），较标准贪心（8820 次, 18.4146 ms）提速 10.56× 且保持 97.94% 质量。

## 基准对比图表

![Benchmark](assets/benchmark.png)

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/hukenovs/chaospy

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- 无（非真实需求安全审计配额项）
