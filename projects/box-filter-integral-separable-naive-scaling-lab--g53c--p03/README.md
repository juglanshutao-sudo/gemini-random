# 2D Box Filter Speed vs Precision Lab: Naive 2D vs Separable vs Sliding Separable vs Integral Image (SAT)

- **批次 / 槽位**: `20270102-g53c` / `P03`
- **类别**: `F` (探索研发基准)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `2/2 unittest (-W error::ResourceWarning)`

## 项目简介
Pure-Python scaling and floating-point drift study comparing Naive 2D, Separable 1D+1D, Sliding Separable, and Summed-Area Table (Integral Image) box filters against an exact math.fsum reference across unit uniform, high-offset (1e9+[0,1]), and cancellation-spike (+/-1e8) regimes (52x52, r=1..15).

## 核心发现与工程亮点
At 52x52, r=15 on High Offset (1e9+[0,1]), Integral Image SAT achieves 2.16 ms (40.4x vs Naive 87.19 ms), but suffers catastrophic cancellation at small radii (r=1: 1.25e-4 abs error vs 3.58e-7 for Separable — 350x worse against exact math.fsum), exposing the classic SAT precision trap.

## 基准实验可视化
![Benchmark Scaling Chart](assets/benchmark.png)

## 真实优秀参照项目与差距分析
- **[Crow (1984) Summed-Area Tables for Texture Mapping](https://doi.org/10.1145/800031.808600)** — 差距分析：Original SAT paper; does not quantify IEEE-754 float64 cancellation against math.fsum on high-offset/spike inputs.
- **[OpenCV cv::boxFilter / cv::integral](https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html)** — 差距分析：Library routines without side-by-side floating-point drift vs speedup trade-off instrumentation.
- **[SciPy ndimage.uniform_filter](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.uniform_filter.html)** — 差距分析：Single separable implementation; lacks SAT vs sliding-sum cancellation comparison.

## 独立审查与 V2 修复摘要
R1-R3 caught P0 naive float64 reference error, P0 invalid negative symlog ticks/collisions on benchmark.png, sliding cancellation drift, and radius==0 int return; V2 added exact math.fsum reference, max_rel_err, clean log error axis, and visually verified benchmark.png.

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
