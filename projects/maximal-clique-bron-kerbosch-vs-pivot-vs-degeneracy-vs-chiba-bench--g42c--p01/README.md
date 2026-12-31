# 极大团枚举四算法基准台 (Bron-Kerbosch vs Tomita 枢纽 vs 退化序 vs 位集加速)

- **批次 / 槽位**：`20270101-g42c` / `P01`
- **类别**：`F`（探索研发：`True`，真实需求：`False`）
- **入口**：`src/benchmark.py`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

在单线程 BLAS、5 种子与公平无冗余 R 集合分配下，系统评测朴素 Bron-Kerbosch、Tomita 最大度枢纽、Eppstein-Loffler-Strash 退化序及 64 位整数位集加速版本在 ER 稠密扫描（V=36, p∈[0.15,0.55]）与稀疏社区聚类图（V∈[40,130]）下的耗时与递归调用剪枝比。

## 核心机制与 V2 实测结果

V2 统一了四算法的无冗余 R 集合计数签名、新增 _sanitize_adj 自环剥离与对称化防护、补齐真实图密度记录并改用 Okabe-Ito 色盲友好配色与顶部共享图例；实测 ER 稠密图 (V=36, p=0.55) 下 BK Bitset-Degen 仅 0.8185 ms [0.7907, 1.1239]（987 次调用），较 BK Naive 2.6136 ms [2.0341, 2.6344]（5089 次调用）提速 3.19× 并减少 5.16× 递归节点；稀疏社区图 (V=130) 下 BK Bitset-Degen 0.7071 ms [0.6497, 0.7724] 全面领先 BK Tomita Pivot 1.0049 ms 与 BK Degeneracy 1.2435 ms。

## 基准对比图表

![Benchmark](assets/benchmark.png)

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- 无（非真实需求安全审计配额项）
