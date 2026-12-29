# Post-Training Quantization Lab: RTN vs AWQ vs Exact Cholesky GPTQ (INT4/INT3)

- **Batch**: `20261230-g7h5` | **Slot**: `P02` | **Category**: `E`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/run_benchmark.py`
- **Reviewers**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Summary
10-seed INT4/INT3 post-training quantization benchmark comparing RTN-PerChan, RTN-Group64, AWQ-Group64, and exact Cholesky GPTQ-Group64 across AR(1)-correlated activations and shifted heavy-tail outlier channels.

## Core Mechanism
Exact upper-triangular Cholesky inverse Hessian R.T @ R = H^{-1} for GPTQ Schur-complement compensation, AWQ per-channel alpha scaling search, N_cal=1024 >> d_in=256 well-conditioned calibration, and shared-axis log MSE visualization.

## Verified V2/V3 Benchmark & Test Results
10 seeds (N_cal=1024, d_in=256): correlated_ar1 INT4 GPTQ 0.00373+/-0.00011 (cos=0.9981, 3.09x lower MSE than RTN-Group64 0.01154); correlated_outliers INT4 GPTQ 0.00390 & AWQ 0.00490 vs RTN-Group64 0.01179; INT3 outliers GPTQ 0.02299 & AWQ 0.02657 vs RTN-Group64 0.06261.

## Verified References
- https://arxiv.org/pdf/2210.17323
- https://github.com/ist-daslab/gptq
- https://arxiv.org/abs/2306.00978
- https://github.com/mit-han-lab/llm-awq
- https://arxiv.org/html/2211.10438v7
