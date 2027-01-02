# 完全背包最小硬币找零多范式求解基准台 (Bottom-Up DP vs Top-Down Memo vs BFS vs Branch-and-Bound)

- **Batch / Slot**: `20270101-g46a` / `P03`
- **Category**: `F` | **Exploration**: `True` | **Real-Demand**: `False`
- **Entry Point**: `src/benchmark.py`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

对比自底向上一维 DP、显式栈去重记忆化搜索、无权最短路 BFS 与降序分支定界（含 GCD 不可达剪枝）在标准美元币制、非规范稠密币制与大间距素数币制（$A=100..4000$）上的 CPU 耗时缩放规律。

## Core Mechanism & Verified V2 Results

V2 严格拒绝非正数/布尔面额输入，为迭代 Top-Down Memo 增加 `scheduled` 位图去重以消除 $O(A\cdot|C|)$ 栈膨胀，为 Branch-and-Bound 增加 `amount % gcd(*coins) != 0` 快速不可达剪枝（R1 P2），并在基准图中补充 `A mod 139` 锯齿剪枝深度注释与结果一致性门禁（R2/R3）。$A=4000$ 实测：分支定界在三类币制下均仅 0.0054–0.0161 ms，较自底向上 1D DP（0.723–0.962 ms）快 45×–144×，BFS 0.826–1.005 ms，Top-Down Memo 2.088–2.435 ms。

## Benchmark Visualization

![Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis

- https://github.com/google/or-tools
- https://github.com/coin-or/Cbc
- https://github.com/TheAlgorithms/Python

**Gap Analysis**: 相较 OR-Tools/CBC 通用整数规划求解器，本项目聚焦轻量单约束找零问题的四种经典范式直接对比；在极端紧密非规范大面额对抗实例下 B&B 仍可能退化，未来可引入动态节点上限与自动回退 DP。

## Adversarial Review & Verification

- **Review Coverage**: 3 independent reviewers (R1 Algorithm Correctness, R2 Benchmark Methodology, R3 Visualization & Data Integrity)
- **Review Summary**: R1 发现非正币值被静默忽略、Top-Down 栈重复压入及 B&B 缺少 GCD 不可达预检；R2/R3 指出需增加一致性校验、GC 禁用与素数币制锯齿说明。V2 全部修复并通过 3/3 单测与 PNG 视觉复验。
- **Visual Verification**: `passed_real_png_visual_inspection`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
