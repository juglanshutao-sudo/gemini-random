# 连续代数黎卡提方程四求解器基准台 (Hamiltonian Schur vs Matrix Sign vs Kleinman-Newton vs SDA Doubling)

- **批次 / 槽位**: `20261231-g37a` / `P01`
- **类别**: `F`（探索研发：`True`，真实需求：`False`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/benchmark.py`

## 项目简介
在单线程 BLAS、5 种子×多重复计时与可控谱展宽 scale∈[1, 100]、状态维数 n∈[8, 32] 下，系统对比 Hamiltonian Schur、Matrix Sign Function、Kleinman-Newton 与 Structure-Preserving Doubling (SDA) 求解 CARE 的速度、后向归一化残差与帕累托前沿。

## 核心机制与 V2 整改亮点
V2 移除 SDA 计时循环中冗余的 A_k 矩阵求逆、为 Kleinman-Newton 增加 Hurwitz 稳定性前置校验与奇异保护、为 Matrix Sign 增加虚轴特征值奇异校验，并修复 Panel D 标签越界；实测 n=32 下 SDA Doubling 仅 0.468±0.010 ms（残差 2.70e-16），较 Hamiltonian Schur（1.061 ms）提速 2.27×、较 Kleinman-Newton（1.902 ms）提速 4.06×，且在 scale=100 病态谱下残差 5.01e-16 优于 Schur（3.08e-15）约 6×。

## 基准图表
![V2 Benchmark](assets/benchmark.png)

## 参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

**差距分析**：SciPy `solve_continuous_are` 与 Slycot `SB02MD` 仅默认单一 Schur/QZ 路径且未内置多求解器单线程配对加速比与病态谱展宽残差实验；本基准台以纯 NumPy/SciPy 独立实现四类核心算法并暴露可复现的配对统计与帕累托图。

## 独立对抗评审与复验
- **评审覆盖**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **评审摘要**：R1 指出 SDA 计时路径存在无用 A_k 矩阵求逆死代码；R2 指出 Kleinman-Newton 对非 Hurwitz 矩阵可能收敛至非稳定支且缺少奇异保护；R3 指出 Panel D 中 Kleinman-Newton 标签溢出右边框。V2 全部修复，新增稳定性与虚轴奇异单测并完成 4 面板 V2 图表视觉复验。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
