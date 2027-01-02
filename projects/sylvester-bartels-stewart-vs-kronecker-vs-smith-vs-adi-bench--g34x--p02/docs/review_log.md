# P02 独立对抗评审与 V0–V3 迭代记录

- **项目**：连续 Sylvester 矩阵方程 AX+XB=C 四求解器基准台 (Bartels-Stewart vs Kronecker vs Smith vs ADI) (`sylvester-bartels-stewart-vs-kronecker-vs-smith-vs-adi-bench--g34x--p02`)
- **批次**：`20261231-g34x`
- **评审配置**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉/静态核验**：`passed_real_png_visual_inspection`

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

SciPy/Slycot 提供生产级单一 Bartels-Stewart 实现，缺乏与 Kronecker、Smith 倍增及 Wachspress ADI 在宽谱条件数下的同台帕累托前沿基准。本项目完整覆盖四类经典算法并量化精度-速度权衡。

## 2. 独立对抗评审发现与 V2 整改闭环
R1 要求预热、单线程 BLAS 与中位数/IQR；R2 指出 ADI 硬截断 0.5 谱下界与纯实偏移在振荡谱下不收敛及 Bartels-Stewart 双 Schur 冗余；R3 指出 Panel B/C 图例遮挡。V2 全部整改并通过 2/2 单元测试与真实 PNG 视觉复验。

## 3. V3 最终复验结论
- 单元测试：`PYTHONPATH=. python3 -m unittest discover -s tests` 全部通过。
- 核心结果：N=36、10× 条件尺度下 Bartels-Stewart 仅 0.542 ms（比 Kronecker 71.037 ms 快 131×，误差 4.72e-15）；Smith 倍增 0.751 ms 且残差最低（6.12e-17）；ADI 经复偏移修复后稳定收敛至 2.52e-11（2.101 ms）。
- 环境限制说明：无 GitHub PAT 凭据（`completed_local_pending_remote_push`）；沙箱无头 Chromium 不可用（`blocked_by_sandbox_chromium_zygote`），所有探索图表均经真实 PNG 视觉检查。
