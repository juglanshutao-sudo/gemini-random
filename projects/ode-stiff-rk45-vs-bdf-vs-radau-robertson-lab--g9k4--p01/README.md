# Stiff ODE Solver Lab: Explicit (RK45, DOP853) vs Implicit (BDF Analytic/FD, Radau IIA)

- **批次 / 槽位**: `20261230-g9k4` / `P01`
- **类别 / 标签**: `F` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

Matched-tolerance work-precision benchmark comparing explicit RK45/DOP853 against implicit BDF (analytic-J & FD-J) and Radau IIA on Robertson chemical kinetics and Van der Pol stiffness scaling.

## 核心机制

Corrected Van der Pol ODE RHS, five-arm explicit/implicit solver comparison including BDF finite-difference Jacobian arm, single-threaded BLAS warmed median+IQR timing (repeats=7), finite-difference Jacobian verification, and Radau 1e-12 reference error.

## V2–V3 实测结果与验收结论

Robertson (rtol=1e-5, repeats=7): RK45 nfev=243260 err=2.40e-5 t=1066.76ms; DOP853 nfev=215042 err=4.80e-4 t=857.38ms; BDF (analytic-J) nfev=320 err=6.07e-5 t=6.86ms; BDF (FD-J) nfev=320 err=6.07e-5 t=7.04ms; Radau (analytic-J) nfev=377 err=2.55e-6 t=4.33ms (246x faster & 9.4x more accurate than RK45). Van der Pol (mu=250): RK45 nfev=507776 err=2.63e-5 t=1939.80ms; BDF (analytic-J) nfev=2221 err=1.39e-2 t=35.27ms; Radau (analytic-J) nfev=3945 err=4.63e-6 t=36.45ms (53x faster).

## V2 独立对抗评审整改摘要

- Fixed Van der Pol RHS equation to standard mu*(1-y1^2)*y2 - y1 and added VdP Radau 1e-12 reference error.
- Added BDF (FD-J) arm for fair analytic-vs-FD Jacobian comparison with warmed repeats=7 median+IQR timing.
- Added t_span validation and finite-difference Jacobian verification unit tests; re-verified 5-arm PNG visually via view_file.

## 参考项目与文献

- https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html
- https://www.unige.ch/~hairer/testset/testset.html
- https://www.unige.ch/~hairer/preprints/coimbra.pdf
- http://archimede.dm.uniba.it/~testset/CWI_reports/testset2003r22.pdf
- https://github.com/jrenaud90/CyRK/releases
