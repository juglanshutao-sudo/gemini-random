# 2D Euclidean Distance Transform Scaling Lab: Felzenszwalb Exact vs Danielsson 4SED, Chamfer 3-4 & Brute-Force

> Batch `20270102-g51a` · Slot `P03` · Category `F` · Status `V3`

Pure-Python 2D EDT scaling benchmark comparing Felzenszwalb-Huttenlocher exact O(N^2) parabolic envelope against inlined Danielsson 4SED, Chamfer 3-4, and brute-force across sparse seeds, 8% dense features, and concentric rings.

## Key Findings & Verification
- **Outcome**: At 120x120, inlined Chamfer 3-4 is fastest (11.74-12.12 ms) with 0.079-0.507 px RMSE (max error 2.28 px on sparse seeds), Danielsson 4SED runs in 20.38-21.92 ms with <=0.010 px RMSE, and Felzenszwalb achieves exact 0.0 RMSE in 12.22-22.89 ms.
- **Automated Verification**: `2/2 unittest`
- **Adversarial Review & V2 Remediation**: Audited by 3 independent adversarial reviewers (R1 Algorithm, R2 Benchmark, R3 Visualization). V2 inlined 4SED and Chamfer inner loops, added strict {0,1} mask validation rejecting strings/invalid values, added max_abs_err_med, and updated chart suptitle & spine padding; 2/2 unit tests pass.

## Benchmark Visualization
![V2 Benchmark Chart](assets/benchmark.png)

## Reference Projects & Gap Analysis
- **[SciPy ndimage.distance_transform_edt](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.distance_transform_edt.html)**: SciPy wraps compiled C exact EDT; our lab compares exact parabolic envelope vs vector-propagation 4SED and integer Chamfer 3-4 RMSE and max-error trade-offs.
- **[OpenCV cv::distanceTransform](https://docs.opencv.org/4.x/d7/d1b/group__imgproc__misc.html)**: OpenCV focuses on chamfer mask approximations; our lab measures exact RMSE/max-abs-error against Felzenszwalb ground truth across three geometric topologies.
- **[Felzenszwalb & Huttenlocher Reference EDT](https://cs.brown.edu/people/pfelzens/dt/)**: Original C++ code covers 1D/2D exact DT only; our lab benchmarks it head-to-head against inlined 4SED and Chamfer 3-4 with reproducible CSV/JSON/PNG outputs.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
