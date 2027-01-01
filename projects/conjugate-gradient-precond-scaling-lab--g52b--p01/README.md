# SPD Linear Solver Scaling Lab: Steepest Descent vs CG vs Jacobi & Symmetric SSOR-PCG

**Batch**: `20270102-g52b` | **Slot**: `P01` | **Category**: `F` | **Status**: `V3`

## Overview
Pure-Python benchmark comparing Steepest Descent, unpreconditioned Conjugate Gradient, Jacobi-PCG, and true symmetric SSOR-PCG (omega=1.2) across well-conditioned dense SPD, anisotropic scaled SPD (cond~1e3), and 2D grid Laplacian systems.

## Key Result
At N=49 on anisotropic SPD, Steepest Descent fails to converge within 400 iterations (87.50 ms, DNF res=0.1686) and unpreconditioned CG takes 89 iters (20.32 ms), whereas Jacobi-PCG (9 iters, 2.30 ms) and Symmetric SSOR-PCG (5 iters, 2.39 ms, res=2.11e-8) achieve 8.5x-36.6x speedups; on 2D Laplacian, SSOR-PCG halves CG iterations (10 vs 21).

## Benchmark Visualization (V2 Verified)
![Benchmark Scaling Chart](assets/benchmark.png)

## Reference Projects & Gap Analysis
- [SciPy scipy.sparse.linalg.cg](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.cg.html) — *Gap*: SciPy wraps compiled Fortran/C kernels; our lab isolates pure-Python algorithmic iteration counts, exact symmetric SSOR preconditioning math, and wall-time trade-offs across controlled SPD regimes.
- [PETSc KSP Krylov Solvers](https://petsc.org/release/manual/ksp/) — *Gap*: PETSc targets distributed HPC clusters; our self-contained lab makes Jacobi vs SSOR preconditioner symmetry and DNF failure modes directly inspectable and reproducible.
- [Saad — Iterative Methods for Sparse Linear Systems (2nd ed.)](https://www-users.cse.umn.edu/~saad/IterMethBook_2ndEd.pdf) — *Gap*: Provides the theoretical foundation for CG and SSOR; our lab empirically quantifies exact iteration counts and runtime crossovers on anisotropic vs Laplacian matrices.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS + 48-row V2 benchmark + view_file visual check
- **Review Summary**: Audited by 3 independent adversarial reviewers (R1 Algorithm, R2 Benchmark, R3 Visualization). V2 fixed non-symmetric SSOR backward solve (M^-1 now exact SPD), zero-diagonal division, omega/non-SPD/NaN/bool validation, gc.disable() adaptive batching, and hollow DNF chart markers; visual check passed.
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
