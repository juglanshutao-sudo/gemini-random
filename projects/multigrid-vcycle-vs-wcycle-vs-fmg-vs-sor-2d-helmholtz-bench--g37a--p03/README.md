# 二维修正 Helmholtz 几何多重网格基准台 (V-Cycle vs W-Cycle vs FMG vs Optimal RB-SOR)

- **批次 / 槽位**: `20261231-g37a` / `P03`
- **类别**: `F`（探索研发：`True`，真实需求：`False`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/benchmark.py`

## 项目简介
在 17×17 至 129×129 二维网格与单线程 BLAS 下，对比几何多重网格 V-Cycle、W-Cycle、Full Multigrid (FMG) 与最优松弛因子红黑 SOR 求解修正 Helmholtz 方程的网格无关收敛性、相对残差与加速比。

## 核心机制与 V2 整改亮点
V2 预缓存红黑棋盘格掩码消除平滑器重复分配、对齐 SOR 与多重网格残差检测口径、禁止负参数 sigma<0 与非 2^k+1 网格输入并修复 4 处 \times 渲染为 NimesN 的排版缺陷；实测 129×129 网格下 FMG 仅需 5 周期 / 17.58±0.37 ms（相对残差 3.07e-09），较 Optimal RB-SOR（454 次迭代 / 203.65±4.16 ms）加速 11.58×，MG V-Cycle（7 周期 / 19.98 ms）加速 10.19×。

## 基准图表
![V2 Benchmark](assets/benchmark.png)

## 参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

**差距分析**：通用稀疏求解器难以直观展示几何多重网格 O(N^2) 网格无关收敛与 O(N^3) SOR 的交叉点；本基准台完整实现全加权限制、双线性插值、V/W/FMG 与最优红黑 SOR 并给出配对加速曲线。

## 独立对抗评审与复验
- **评审覆盖**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **评审摘要**：R1 指出 rb_gs_smooth 每步重分配 np.indices 掩码且 SOR 残差检测周期不对称；R2 指出 sigma<0 导致数值发散 NaN 及非 2^k+1 网格崩溃；R3 指出 \times 误转义为 NimesN 与 Panel D x 轴刻度稀疏。V2 全部修复并重跑基准通过 4 面板视觉复验。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
