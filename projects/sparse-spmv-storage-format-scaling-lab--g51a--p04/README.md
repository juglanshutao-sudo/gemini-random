# Sparse Matrix-Vector Multiplication (SpMV) Storage Format Scaling Lab: CSR vs CSC vs COO vs ELLPACK

> Batch `20270102-g51a` · Slot `P04` · Category `F` · Status `V3`

Pure-Python SpMV benchmark comparing CSR, CSC, COO, and ELLPACK on SpMV runtime, format conversion build time, and scalar memory footprint across 5-point stencils, random sparse graphs, and hub-row skewed power-law matrices.

## Key Findings & Verification
- **Outcome**: At N=2025 on hub-skewed matrices, CSR executes SpMV in 0.60 ms (21,238 entries, 7.88 ms build) whereas ELLPACK explodes 72.6x in runtime (43.76 ms), 11.8x in build time (92.76 ms), and 96.5x in memory (2,049,300 entries).
- **Automated Verification**: `2/2 unittest`
- **Adversarial Review & V2 Remediation**: Audited by 3 independent adversarial reviewers (R1 Algorithm, R2 Benchmark, R3 Visualization). V2 added (r, c) bounds validation, duplicate triplet coalescing, ELLPACK -1 padding sentinel, build_ms timing, SpMV correctness assertions, and CSR (Mem = CSC) legend clarity; 2/2 unit tests pass.

## Benchmark Visualization
![V2 Benchmark Chart](assets/benchmark.png)

## Reference Projects & Gap Analysis
- **[SciPy scipy.sparse (csr/csc/coo)](https://docs.scipy.org/doc/scipy/reference/sparse.html)**: SciPy omits ELLPACK and hides format-build overhead in Cython; our lab exposes pure-Python build_ms, SpMV runtime, and ELLPACK padding blowup side-by-side.
- **[NVIDIA cuSPARSE Storage Formats](https://docs.nvidia.com/cuda/cusparse/)**: cuSPARSE targets GPU warps; our lab provides a portable CPU/Python pedagogical benchmark showing why hub-skewed rows destroy ELLPACK efficiency.
- **[SuiteSparse / GraphBLAS](https://people.engr.tamu.edu/davis/suitesparse.html)**: SuiteSparse targets production C solvers; our lab delivers controlled synthetic regimes with exact SpMV equivalence assertions and duplicate-triplet coalescing.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
