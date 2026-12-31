# 单纯形约束二次规划四求解器基准台 (Frank-Wolfe vs Away-Step vs Pairwise vs PGD)

- **批次 / 槽位**：`20270101-g42c` / `P02`
- **类别**：`F`（探索研发：`True`，真实需求：`False`）
- **入口**：`src/benchmark.py`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

在单线程 BLAS、统一初始顶点与预计算 Lipschitz 常数 L 的公平条件下，评测朴素 Frank-Wolfe、Away-Step FW、Pairwise FW 与欧氏投影梯度下降（PGD）在条件数 κ∈[5,400] 与维度 N∈[20,140] 下的对偶间隙、迭代收敛率与耗时帕累托前沿。

## 核心机制与 V2 实测结果

V2 修复了 V1 中 PGD 在计时区内重复 SVD 求谱范数 L、初始点不对称（顶点 vs 质心）及 max_iter=500 截断偏差，新增 Pairwise FW 增量梯度 O(n) 更新与单纯形重归一化；实测 κ=400 (N=40) 下 Pairwise FW（6.6956 ms [5.5471, 8.0966], 628 步）、PGD（10.6257 ms, 937 步）与 Away-Step FW（15.3150 ms, 1168 步）全部线性收敛至 tol=1e-7 以下，而朴素 FW 在 1500 步上限仍滞留于 3.51e-02；N=140, κ=50 下 Pairwise FW 仅 1.2787 ms [1.1608, 1.4441]（94 步），领先 PGD 1.5455 ms 与 Away-Step FW 3.1355 ms。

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
