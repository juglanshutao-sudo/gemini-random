# Review & Remediation Log — P01 (pde-heat-ftcs-vs-btcs-vs-crank-nicolson-vs-spectral-lab--g16v--p01)

- **Batch**: `20261230-g16v`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 用总变差超额量 ΔTV 替代仅看全局极值的 overshoot 指标，在方波脉冲 r=0.2..16 扫描中清晰复现 Crank-Nicolson 非单调振铃（ΔTV 升至 2.6106）与 BTCS 严格 TVD（0.0）。
- 将 BTCS/CN 内部线性求解器从纯 Python 循环升级为 scipy.linalg.solve_banded (LAPACK)，移除步数截断并改用对数耗时轴与无遮挡图例布局。
- 补齐自定义域长 L 参数、网格对齐方波 [0.25, 0.75] 与边界输入校验，并在平滑 CFL 扫描中注入 1e-6 奈奎斯特扰动，经 view_file 实图复验。

## Post-Remediation Verification

单线程实测：注入 1e-6 奈奎斯特扰动后 FTCS 在 r>0.5 处迅速失稳（r=1.024 时 L2=6061.73），而 BTCS、Crank-Nicolson 与 Spectral 全程无条件稳定；不连续方波脉冲（t=0.40）下 BTCS 在 r=0.20..16.38 全程保持 ΔTV=0.0（严格单调 TVD），而 Crank-Nicolson 在 r=4.10/8.19/16.38 出现显著非单调振铃（ΔTV=0.2673 / 1.0792 / 2.6106）；N=513 固定 100 步单线程耗时：Spectral (0.036 ms) < FTCS (0.961 ms) < LAPACK BTCS (1.438 ms) < LAPACK CN (1.951 ms)。
