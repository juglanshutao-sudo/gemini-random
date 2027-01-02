# 2D Median Filter Scaling Lab: Naive Timsort vs Quickselect vs Huang Sliding Histogram vs Separable Approx

- **批次 / 槽位**: `20270102-g53c` / `P02`
- **类别**: `F` (探索研发基准)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `3/3 unittest (-W error::ResourceWarning)`

## 项目简介
Pure-Python benchmark comparing exact 2D Naive Sort (C Timsort), Quickselect, Huang (1979) O(r) sliding 256-bin histogram, and approximate Separable 1D+1D median across 10%/30% salt-and-pepper and sharp-checker denoising regimes (44x44, r=1..6).

## 核心发现与工程亮点
At 44x44, r=6 on 30% S&P noise, Huang's O(r) histogram reaches 9.87 ms (4.03x faster than C Timsort 39.76 ms and 9.68x faster than Python Quickselect 95.58 ms) with exact parity (mae_vs_exact=0.0, mae_vs_clean=1.3771), while Separable 1D+1D drops to 3.36 ms at the cost of corner/edge distortion (mae_vs_exact=10.5122 on sharp checker).

## 基准实验可视化
![Benchmark Scaling Chart](assets/benchmark.png)

## 真实优秀参照项目与差距分析
- **[OpenCV cv::medianBlur](https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html)** — 差距分析：Production C++ implementation without pure-Python Quickselect vs Timsort constant-factor analysis.
- **[SciPy ndimage.median_filter](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.median_filter.html)** — 差距分析：No built-in separable-approximation vs exact-2D MAE distortion breakdown.
- **[Huang, Yang & Tang (1979) Fast 2D Median Filtering](https://doi.org/10.1109/TASSP.1979.1163188)** — 差距分析：Seminal O(r) histogram algorithm paper without reproducible 3-regime denoising benchmark.

## 独立审查与 V2 修复摘要
R1-R3 flagged missing mae_vs_exact metric, unvalidated mae_score dimensions, weak separable approximation tests, and overlapping exact-algorithm curves; V2 added mae_vs_exact, strict shape checks, interleaved 3x5 timing, and curve-overlap annotation.

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
