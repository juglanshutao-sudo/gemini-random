# Numerical Quadrature Lab: Simpson vs Gauss-Legendre vs Clenshaw-Curtis (FFT) vs Tanh-Sinh

- **批次 / 槽位**: `20261230-g10p` / `P01`
- **类别 / 标签**: `F` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

Accuracy-per-evaluation and setup-vs-eval benchmark comparing Composite Simpson, Gauss-Legendre, O(n log n) FFT Waldvogel Clenshaw-Curtis, and overflow-free Tanh-Sinh across analytic, endpoint-singular, and oscillatory integrands.

## 核心机制

True O(n log n) FFT Waldvogel Clenshaw-Curtis weights, log2(n)-scaled Tanh-Sinh with trapezoidal endpoint half-weights and overflow-free sech^2, honest closed-rule endpoint infinity handling (no eps hack), and separated setup_ms vs eval_ms single-threaded timing.

## V2–V3 实测结果与验收结论

n=65 (cached, single-threaded BLAS): runge_smooth Gauss-Legendre 6.237e-12 (setup 0.824ms) vs Clenshaw-Curtis 2.860e-11 (setup 0.010ms, 82x faster setup) vs Simpson 9.100e-09 vs Tanh-Sinh 3.481e-03; endpoint_singularity Tanh-Sinh 0.000e+00 (exact float64) vs Gauss-Legendre 1.329e-02 (Simpson/Clenshaw-Curtis INF at f(0)); oscillatory_cos20 Clenshaw-Curtis 5.551e-17 vs Gauss-Legendre 3.580e-15 vs Simpson 1.176e-04.

## V2 独立对抗评审整改摘要

- Removed closed-rule eps=1e-12 endpoint hack; reported honest inf for Simpson/Clenshaw-Curtis on f(0)=inf with yellow Panel 2 callout.
- Upgraded Clenshaw-Curtis to true O(n log n) FFT Waldvogel weights and Tanh-Sinh to log2(n)-scaled t_max, trapezoidal half-weights, and overflow-free sech^2.
- Separated setup_ms vs eval_ms timing and visually verified V2 quadrature_benchmark.png via view_file.

## 参考项目与文献

- https://epubs.siam.org/doi/10.1137/060659831
- https://ems.press/content/serial-article-files/41766
- https://docs.scipy.org/doc/scipy-1.18.0/reference/generated/scipy.integrate.tanhsinh.html
- https://mpmath.org/doc/current/calculus/integration.html
- https://github.com/sigma-py/quadpy
