# 2D Morphological Dilation Scaling Lab: Naive 2D vs Separable vs Monotonic Deque vs Van Herk/Gil-Werman

- **批次 / 槽位**: `20270102-g53c` / `P01`
- **类别**: `F` (探索研发基准)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `3/3 unittest (-W error::ResourceWarning)`

## 项目简介
Pure-Python benchmark comparing Naive 2D O(N^2 r^2), Separable 1D+1D O(N^2 r), Monotonic Deque O(N^2), and Van Herk/Gil-Werman prefix-suffix O(N^2) flat grayscale dilation across binary blobs, smooth gradients, and uniform noise (48x48, r=1..12).

## 核心发现与工程亮点
At 48x48 with r=12 (25x25 window), all four exact algorithms achieve max_abs_err=0.0; Monotonic Deque reaches 1.84 ms (37.0x vs Naive 67.92 ms on binary blobs) and Van Herk reaches 2.98 ms (22.8x), proving O(1)-in-r scaling while revealing Python deque C-extension advantage over pure-Python prefix-suffix block loops.

## 基准实验可视化
![Benchmark Scaling Chart](assets/benchmark.png)

## 真实优秀参照项目与差距分析
- **[OpenCV cv::dilate (imgproc)](https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html)** — 差距分析：C++/SIMD production implementation; lacks pure-Python algorithmic scaling comparison across Van Herk vs deque.
- **[scikit-image morphology.dilation](https://scikit-image.org/docs/stable/api/skimage.morphology.html)** — 差距分析：Exposes single optimized backend rather than side-by-side O(r^2)/O(r)/O(1)-in-r instrumentation.
- **[Van Herk (1992) / Gil & Werman (1993) 1D Max Filter](https://doi.org/10.1016/0167-8655(92)90069-C)** — 差距分析：Theoretical 3-comparisons/pixel paper without reproducible Python timing + IQR benchmark suite.

## 独立审查与 V2 修复摘要
Independent R1-R3 reviews caught a P0 short-circuit bug (k >= n instead of radius >= n - 1 causing 646 mismatches on wide radii), float('inf') OverflowError on huge ints, and non-interleaved timing jitter; V2 fixed all issues, re-ran 3x5 interleaved trials, and visually verified benchmark.png.

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
