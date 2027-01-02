# 独立对抗评审与 V0–V3 迭代日志 (P01)

- **项目**: `care-riccati-sign-function-vs-kleinman-newton-vs-schur-vs-doubling-bench--g37a--p01`
- **批次**: `20261231-g37a`
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

- **差距分析**: SciPy `solve_continuous_are` 与 Slycot `SB02MD` 仅默认单一 Schur/QZ 路径且未内置多求解器单线程配对加速比与病态谱展宽残差实验；本基准台以纯 NumPy/SciPy 独立实现四类核心算法并暴露可复现的配对统计与帕累托图。

## 2. 独立对抗评审发现与 V2 整改闭环
- **核心发现与修复**: R1 指出 SDA 计时路径存在无用 A_k 矩阵求逆死代码；R2 指出 Kleinman-Newton 对非 Hurwitz 矩阵可能收敛至非稳定支且缺少奇异保护；R3 指出 Panel D 中 Kleinman-Newton 标签溢出右边框。V2 全部修复，新增稳定性与虚轴奇异单测并完成 4 面板 V2 图表视觉复验。
- **核心实现更新**: V2 移除 SDA 计时循环中冗余的 A_k 矩阵求逆、为 Kleinman-Newton 增加 Hurwitz 稳定性前置校验与奇异保护、为 Matrix Sign 增加虚轴特征值奇异校验，并修复 Panel D 标签越界；实测 n=32 下 SDA Doubling 仅 0.468±0.010 ms（残差 2.70e-16），较 Hamiltonian Schur（1.061 ms）提速 2.27×、较 Kleinman-Newton（1.902 ms）提速 4.06×，且在 scale=100 病态谱下残差 5.01e-16 优于 Schur（3.08e-15）约 6×。

## 3. V3 验收核验
- **单元测试**: `PASS`
- **视觉/运行核验**: `passed_real_png_visual_inspection`
- **交付状态**: `completed_local_pending_remote_push`（受沙箱无 GitHub PAT 限制，完整多分支本地仓库已打包交付）
