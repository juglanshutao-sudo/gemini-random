# 1D 热传导 PDE 数值求解器稳定性与精度实验室 (FTCS vs BTCS vs Crank-Nicolson vs Spectral DST)

- **批次 / 槽位**: `20261230-g16v` / `P01`
- **类别 / 标签**: `F` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

对比 1D 热传导方程在光滑正弦、网格对齐方波脉冲、三角尖点与高频刚性 4 类工况下，显式 FTCS、LAPACK 带状求解器隐式 BTCS、二阶 Crank-Nicolson 与精确时间推进 DST-I 谱方法在 CFL 稳定性、非单调振铃 ΔTV 与单线程求解耗时上的工程权衡。

## 核心机制

将 BTCS 与 Crank-Nicolson 升级为 scipy.linalg.solve_banded (LAPACK) 公平对比 C 级 FFT，光滑工况注入 1e-6 奈奎斯特扰动激发真实 FTCS 指数发散，方波工况以总变差超额量 ΔTV = max(0, TV(u) - TV(u0)) 量化 Crank-Nicolson 边缘振铃与 BTCS 严格 TVD 特性。

## V2–V3 实测结果与验收结论

单线程实测：注入 1e-6 奈奎斯特扰动后 FTCS 在 r>0.5 处迅速失稳（r=1.024 时 L2=6061.73），而 BTCS、Crank-Nicolson 与 Spectral 全程无条件稳定；不连续方波脉冲（t=0.40）下 BTCS 在 r=0.20..16.38 全程保持 ΔTV=0.0（严格单调 TVD），而 Crank-Nicolson 在 r=4.10/8.19/16.38 出现显著非单调振铃（ΔTV=0.2673 / 1.0792 / 2.6106）；N=513 固定 100 步单线程耗时：Spectral (0.036 ms) < FTCS (0.961 ms) < LAPACK BTCS (1.438 ms) < LAPACK CN (1.951 ms)。

## V2 独立对抗评审整改摘要

- 用总变差超额量 ΔTV 替代仅看全局极值的 overshoot 指标，在方波脉冲 r=0.2..16 扫描中清晰复现 Crank-Nicolson 非单调振铃（ΔTV 升至 2.6106）与 BTCS 严格 TVD（0.0）。
- 将 BTCS/CN 内部线性求解器从纯 Python 循环升级为 scipy.linalg.solve_banded (LAPACK)，移除步数截断并改用对数耗时轴与无遮挡图例布局。
- 补齐自定义域长 L 参数、网格对齐方波 [0.25, 0.75] 与边界输入校验，并在平滑 CFL 扫描中注入 1e-6 奈奎斯特扰动，经 view_file 实图复验。

## 参考项目与文献

- https://www.cambridge.org/core/journals/mathematical-proceedings-of-the-cambridge-philosophical-society/article/practical-method-for-numerical-evaluation-of-solutions-of-partial-differential-equations-of-the-heatconduction-type/B3230893A53384D418228AB39D41A451
- https://math.mit.edu/classes/18.336/index.html
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.solve_banded.html
- https://docs.scipy.org/doc/scipy/reference/fft.html
- https://numpy.org/doc/2.1/reference/routines.fft.html
