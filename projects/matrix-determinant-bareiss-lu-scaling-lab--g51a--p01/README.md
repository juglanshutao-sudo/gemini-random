# Matrix Determinant Scaling Lab: Bareiss Exact vs LU, Scaled Householder QR & Unpivoted Gaussian

> Batch `20270102-g51a` · Slot `P01` · Category `F` · Status `V3`

Pure-Python benchmark comparing exact fraction-free Bareiss integer determinant against LU partial pivoting, scaled Householder QR, and unpivoted Gaussian elimination across well-conditioned, small-pivot, and tridiagonal banded matrices.

## Key Findings & Verification
- **Outcome**: At N=60, Bareiss achieves 0.0 relative error (25.18 ms well-cond, 40.05 ms small-pivot, 11.81 ms tridiagonal), while LU partial pivot runs 3.4x-20.0x faster (7.32 ms / 7.30 ms / 0.59 ms) at 1.43e-14 to 3.49e-14 median relative error; unpivoted Gaussian degrades to 6.16e-12 max error.
- **Automated Verification**: `3/3 unittest`
- **Adversarial Review & V2 Remediation**: Audited by 3 independent adversarial reviewers (R1 Algorithm, R2 Benchmark, R3 Visualization). V2 remediated Householder norm overflow on 1e+-200 matrices, LU diagonal product overflow, symlog exact-zero error axis, warmup + statistics.quantiles IQR, and max relative error reporting; 3/3 unit tests pass.

## Benchmark Visualization
![V2 Benchmark Chart](assets/benchmark.png)

## Reference Projects & Gap Analysis
- **[SymPy Matrix.det(method='bareiss')](https://docs.sympy.org/latest/modules/matrices/matrices.html)**: SymPy focuses on symbolic generality; our lab isolates pure-Python exact big-int scaling vs float64 error growth across controlled matrix regimes.
- **[LAPACK dgetrf / dgeqrf](https://www.netlib.org/lapack/)**: LAPACK relies on compiled BLAS float64 kernels; our lab pairs scaled Householder QR and LU pivoting with exact Bareiss ground truth on symlog error axes.
- **[FLINT fmpz_mat_det](https://flintlib.org/doc/fmpz_mat.html)**: FLINT uses modular/CRT C algorithms; our lab quantifies exact Python big-int bit-growth overhead vs banded/dense float64 pivoting.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
