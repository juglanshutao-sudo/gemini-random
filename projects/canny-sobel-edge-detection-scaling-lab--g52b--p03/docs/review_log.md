# Review & Remediation Log — P03 (20270102-g52b)

## Independent Adversarial Reviews (R1–R3)
- **R1 (Algorithm Correctness)**:
  - **[P0]** Canny non-maximum suppression (NMS) had swapped 45° and 135° diagonal neighbor directions in image coordinates (row-down, col-right).
  - **[P1]** Missing validation for `low > high`, negative thresholds, and mismatched `edge_f1` mask shapes.
- **R2 (Benchmark Methodology)** & **R3 (Visualization & Data Integrity)**:
  - **[P0/P1]** `checker_grid` was noiseless and saturated F1=1.0 for all 4 detectors, leaving two degenerate F1 panels; raw vs Gaussian-smoothed Canny distinction needed explicit legend clarity.

## V2 Remediation & Verification
- Fixed 45°/135° diagonal NMS neighbors (noisy_disk F1 jumped from `0.9241` to `0.9583` at 112x112!).
- Added `low > high`, negative threshold, and `edge_f1` shape-mismatch validation.
- Introduced Gaussian noise (`sigma=0.11`) to `checker_grid`, clarified `(raw)` vs `(Gauss+NMS+Hyst)` in legend, added `"All 4 detectors saturate F1 = 1.00"` note on `Clean Disk Shape`, and enabled `gc.disable()` adaptive batching.
- Visually verified V2 `assets/benchmark.png` via `view_file`.
