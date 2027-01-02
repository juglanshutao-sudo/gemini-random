# 迭代与对抗评审记录 — P03 (lowrank-svd-randomized-halko-vs-golub-kahan-vs-power-vs-full-bench--g36z--p03)

## 1. 参照项目（>=3 真实链接）与差距分析

- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

**差距分析**：NumPy `linalg.svd` 仅做全量分解，SciPy `svds` 封装 ARPACK/PROPACK 但未与 Halko 随机化幂迭代在同子空间预算下对比指数谱与慢衰减代数谱的精度-速度拐点。

## 2. 独立对抗评审记录（V1 → V2 整改）

- **评审配置**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- R1 (Methodology): 统一所有迭代引擎的子空间维度 `l = k + p = 20`，避免 V1 中 Lanczos 多用 4 维的不公平优势；采用 5 种子×5 重复中位数计时。
- R2 (Math/Numerical): 修复 `svd_golub_kahan` 在 `beta < 1e-13` 或 `alpha < 1e-13` 触发不变子空间时继续循环引入零向量破坏正交性的缺陷，改为安全早停并截断双对角矩阵；补充 `k > min(m, n)` 校验与低秩精确矩阵单测。
- R3 (Visual/Stats): 修复 `×` 符号断行，将 Panel C 对数柱状图改为散点+IQR 误差棒以消除基线失真，调整 Panel D 标签位置，视觉复验通过。

## 3. V2/V3 自动化测试与视觉复验结果

- **单元测试**：`python3 -m unittest discover -s tests` 全部通过（`tests_passed: true`）。
- **视觉检查**：`passed_real_png_visual_inspection`。
- **远端同步状态**：`completed_local_pending_remote_push`（当前沙箱无 GitHub PAT，完整多分支 Git 历史通过归档包与一键推送命令交付）。
