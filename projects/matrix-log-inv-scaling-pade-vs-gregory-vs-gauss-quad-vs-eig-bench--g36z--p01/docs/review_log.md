# 迭代与对抗评审记录 — P01 (matrix-log-inv-scaling-pade-vs-gregory-vs-gauss-quad-vs-eig-bench--g36z--p01)

## 1. 参照项目（>=3 真实链接）与差距分析

- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

**差距分析**：SciPy 的 `scipy.linalg.logm` 聚焦通用复矩阵 Schur-Parlett 实现，NumPy 仅提供标量/特征值原语，Slycot 偏重控制论 Riccati/Lyapunov 求解；三者均未在同一条件数与维度网格上将 ISS-Padé、ISS-Gregory、无反缩放 Gauss-Legendre 与对称谱分解并排量化。

## 2. 独立对抗评审记录（V1 → V2 整改）

- **评审配置**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- R1 (Methodology): 修复 V1 以 `scipy.linalg.logm` 为真值引入 O(1e-13) 基准噪声的问题，改为精确解析真值 `Q diag(log(lambda)) Q^T`；统一 ISS-Padé 与 ISS-Gregory 的反缩放阈值 `tol=0.25`；改为 5 种子×5 重复中位数计时并补充完整实验元数据。
- R2 (Math/Numerical): 修复 `_inv_scale` 对非 SPD/负特征值/奇异矩阵静默取实部的问题，显式检查对称正定性并抛出 `ValueError`，补充非 SPD 与奇异矩阵边界单测。
- R3 (Visual/Stats): 修复原始字符串转义导致 `×` 渲染为 `imes` 的问题；修复 Panel D 标注裁切与对数刻度误差棒截断，4 面板 PNG 经真实视觉检查确认清晰无重叠。

## 3. V2/V3 自动化测试与视觉复验结果

- **单元测试**：`python3 -m unittest discover -s tests` 全部通过（`tests_passed: true`）。
- **视觉检查**：`passed_real_png_visual_inspection`。
- **远端同步状态**：`completed_local_pending_remote_push`（当前沙箱无 GitHub PAT，完整多分支 Git 历史通过归档包与一键推送命令交付）。
