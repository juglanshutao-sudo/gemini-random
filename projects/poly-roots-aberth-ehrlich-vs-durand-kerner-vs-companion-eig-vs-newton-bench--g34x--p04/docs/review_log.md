# P04 独立对抗评审与 V0–V3 迭代记录

- **项目**：多项式全复根求解器基准台 (Aberth-Ehrlich vs Durand-Kerner vs Companion QR vs Newton-Horner) (`poly-roots-aberth-ehrlich-vs-durand-kerner-vs-companion-eig-vs-newton-bench--g34x--p04`)
- **批次**：`20261231-g34x`
- **评审配置**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉/静态核验**：`passed_real_png_visual_inspection`

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy
- https://github.com/python-control/Slycot

NumPy np.roots 仅封装伴随矩阵 QR，缺少与现代同时迭代法（Aberth-Ehrlich / Durand-Kerner）在聚集重根病态族下的误差-速度对照。本项目量化了纯 Python 同时迭代与编译 LAPACK QR 的实测边界。

## 2. 独立对抗评审发现与 V2 整改闭环
R1/R2 发现 V1 Newton-Horner 在 d=28 聚集根下因降阶误差累积发散且 Cauchy 半径被硬截断在 2.5；R3 发现 Panel A 对数坐标 mean-std<=0 导致误差棒向下冲出底轴。V2 全部修复并通过 3/3 单元测试与真实 PNG 视觉复验。

## 3. V3 最终复验结论
- 单元测试：`PYTHONPATH=. python3 -m unittest discover -s tests` 全部通过。
- 核心结果：d=28 聚集根下 V2 Newton-Horner 经原多项式抛光后 Hausdorff 误差降至 5.36e-11（残差 7.89e-16），与其余三法持平；Aberth-Ehrlich（2.038 ms）比 Durand-Kerner（3.222 ms）快 1.58×；Companion QR 达 0.351 ms。
- 环境限制说明：无 GitHub PAT 凭据（`completed_local_pending_remote_push`）；沙箱无头 Chromium 不可用（`blocked_by_sandbox_chromium_zygote`），所有探索图表均经真实 PNG 视觉检查。
