# V0–V3 迭代与对抗评审记录 — P03 (matmul-strassen-vs-winograd-vs-blocked-tiled-vs-schoolbook-bench--g35y--p03)

## 1. 参照项目调研与差距分析
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy
- https://github.com/python-control/Slycot

- **差距分析**：相较教科书式 Strassen 示例忽略高精度抵消代价与 BLAS 叶节点效应，本项目同时量化实用叶节点下的有效吞吐与内维极端量级下的 $10^6\times$ 相对误差漂移。

## 2. 独立对抗评审覆盖
- **评审配置**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉/界面验证**：`passed_real_png_visual_inspection`

## 3. 评审缺陷与 V2 整改闭环
- R1 (Methodology, P0): 缺少 A @ B 参照且外维放缩掩盖 Strassen 误差 -> V2 增加 NumPy BLAS 曲线并改为内维放缩 D/D^-1 构造病态乘积。
- R2 (Math/Numerical, P1): 非方阵输入触发崩溃 -> V2 增加任意矩形矩阵 2 幂填充与裁切还原逻辑并补充单测。
- R3 (Visual/Stats, P0/P1): Panel C 误差无区分度且加速比缺 IQR -> V2 重绘内维误差柱图（跨越 6 个数量级）与配对加速比 IQR，视觉复验通过。

## 4. V3 最终复验结论
- **实测结果**：N=512: NumPy BLAS 5.007 ms (53.61 GFLOP/s) | Blocked 26.519 ms (10.12) | Winograd 27.779 ms (9.66) | Strassen 30.359 ms (8.84) | Schoolbook 237.934 ms (1.13). N=128 inner scale 10^8: Strassen 1.66e-10 / Winograd 3.39e-10 vs Blocked 3.99e-16.
- **自动化测试**：`unittest` 全部通过（`tests_passed: true`）。
- **交付状态**：`V3` / `completed_local_pending_remote_push`（因沙箱无 GitHub PAT，随完整多分支归档交付）。
