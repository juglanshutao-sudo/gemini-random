# 1D Heat Equation: FTCS CFL Instability vs Crank–Nicolson Lab (`heat-equation-cn-stability--gem3f9e--p14`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P14` · **Category**: `F`
- **Entrypoint**: `index.html` · **Independent Reviews**: `1`

## Overview
Interactive 1D heat-equation PDE studio and Python numerical verifier contrasting explicit FTCS CFL instability (r > 0.5) against unconditionally stable 2nd-order implicit Crank–Nicolson (Thomas tridiagonal solver) and exact Fourier solution.

## Independent Audit & V3 Iteration
Reviewer C verified exact CN Thomas solver, empirical 2nd-order convergence [2.011, 2.003], and FTCS blowup (L2=307.911 vs CN 4.69e-4 at r=0.56); V3 added an interactive 1e-3 Nyquist noise toggle in index.html so CFL blowup manifests vividly in-browser.

## References
- [Crank & Nicolson (1947) A Practical Method for Numerical Evaluation of Solutions of PDEs of the Heat-Conduction Type, Math. Proc. Cambridge Phil. Soc.](https://doi.org/10.1017/S0305004100023197)
- [LeVeque, R. J. (2007) Finite Difference Methods for Ordinary and Partial Differential Equations, SIAM](https://epubs.siam.org/doi/book/10.1137/1.9780898717839)
- [Thomas Algorithm (Tridiagonal Matrix Algorithm) Reference](https://en.wikipedia.org/wiki/Tridiagonal_matrix_algorithm)
