# 2D Edge Detection Scaling Lab: Roberts 2x2, Sobel 3x3 & Scharr 3x3 vs Full Canny Pipeline

**Batch**: `20270102-g52b` | **Slot**: `P03` | **Category**: `F` | **Status**: `V3`

## Overview
Pure-Python 2D edge detection benchmark comparing Roberts 2x2, Sobel 3x3, Scharr 3x3, and full Canny (Gaussian smoothing + Sobel gradients + 4-direction NMS + double-threshold hysteresis) across clean disk, Gaussian noisy disk (sigma=0.14), and noisy checkerboard (sigma=0.11) regimes.

## Key Result
At 112x112 on noisy disk (sigma=0.14), raw Roberts collapses to F1=0.1619 (4.08 ms), Scharr F1=0.4212 (11.78 ms), and Sobel F1=0.5553 (12.04 ms), while full Canny sustains F1=0.9583 (19.03 ms, up from V1's 0.9241 after fixing 45/135-deg NMS); on noisy checkerboard, Canny reaches F1=0.9972 vs Roberts 0.5956.

## Benchmark Visualization (V2 Verified)
![Benchmark Scaling Chart](assets/benchmark.png)

## Reference Projects & Gap Analysis
- [OpenCV cv::Canny & Sobel](https://docs.opencv.org/4.x/da/d22/tutorial_py_canny.html) — *Gap*: OpenCV executes opaque C++ SIMD kernels; our lab exposes exact NMS directional quantization and 1px-tolerance F1 accuracy vs runtime curves.
- [scikit-image skimage.feature.canny](https://scikit-image.org/docs/stable/auto_examples/edges/plot_canny.html) — *Gap*: scikit-image does not benchmark raw Roberts/Sobel/Scharr against Canny under controlled Gaussian noise with exact pixel-tolerance F1 scoring.
- [Canny (1986) — A Computational Approach to Edge Detection](https://ieeexplore.ieee.org/document/4767851) — *Gap*: Defines the theoretical optimal edge detector; our lab empirically measures its noise-resilience F1 gain against raw gradient operators.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS + 48-row V2 benchmark + view_file visual check
- **Review Summary**: Audited by 3 independent adversarial reviewers (R1 Algorithm, R2 Benchmark, R3 Visualization). V2 fixed swapped 45/135-deg Canny NMS neighbor directions (boosting noisy_disk F1 from 0.9241 to 0.9583), added threshold/shape validation, noisy checkerboard regime, gc.disable() batching, and saturation annotation; visual check passed.
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
