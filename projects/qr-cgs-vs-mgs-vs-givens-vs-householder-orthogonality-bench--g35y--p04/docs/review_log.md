# V0–V3 迭代与对抗评审记录 — P04 (qr-cgs-vs-mgs-vs-givens-vs-householder-orthogonality-bench--g35y--p04)

## 1. 参照项目调研与差距分析
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy
- https://github.com/python-control/Slycot

- **差距分析**：相较通用线性代数库仅暴露 LAPACK Householder 接口，本项目在同一条件数生成框架下复现 CGS $O(\varepsilon\kappa^2)$、MGS $O(\varepsilon\kappa)$ 与 Householder/Givens $O(\varepsilon)$ 正交性层级。

## 2. 独立对抗评审覆盖
- **评审配置**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉/界面验证**：`passed_real_png_visual_inspection`

## 3. 评审缺陷与 V2 整改闭环
- R1 (Methodology, P1/P2): 缺少环境元数据与 Givens 循环开销标注 -> V2 在 JSON 中记录完整环境与单线程 BLAS 元数据。
- R2 (Math/Numerical, P1): m<n 宽矩阵返回形状不统一及零列正交性损坏 -> V2 统一精简 QR 维度并妥善处理零范数列。
- R3 (Visual/Stats, P2): Givens 被遮挡、字面 _F 与 Panel D 无簇标注 -> V2 采用空心菱形+虚线叠加、正规 Mathtext（并在 PNG 复验中修正 \top/\times 转义）与帕累托簇标注。

## 4. V3 最终复验结论
- **实测结果**：N=48, kappa=1e10 (5 seeds): CGS orth=9.95e+00 (0.453 ms) | MGS orth=3.36e-07 (0.753 ms) | Householder orth=6.30e-15 (1.302 ms) | Givens orth=7.08e-15 (10.404 ms). All recon errors 2.29e-16..7.54e-16.
- **自动化测试**：`unittest` 全部通过（`tests_passed: true`）。
- **交付状态**：`V3` / `completed_local_pending_remote_push`（因沙箱无 GitHub PAT，随完整多分支归档交付）。
