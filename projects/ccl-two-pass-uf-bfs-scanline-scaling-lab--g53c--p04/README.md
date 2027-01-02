# 2D Connected-Component Labeling Scaling Lab: BFS vs DFS vs Two-Pass Union-Find vs Run-Length Scanline UF

- **批次 / 槽位**: `20270102-g53c` / `P04`
- **类别**: `F` (探索研发基准)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `2/2 unittest (-W error::ResourceWarning)`

## 项目简介
Pure-Python 4-connectivity CCL benchmark comparing Flood-Fill BFS, Flood-Fill DFS, Two-Pass Union-Find (path compression + rank), and Run-Length Scanline UF across sparse dots (p=0.20), 2D percolation threshold (p=0.59), and dense horizontal bars + bridges (N=32..128).

## 核心发现与工程亮点
At 128x128 (16,384 px), performance flips sharply by topology: DFS (4.78 ms, 291.8 us/kpx) and Two-Pass UF (4.81 ms) lead on sparse dots (~1,995 comps); Two-Pass UF leads at percolation (8.00 ms, 488.5 us/kpx, ~524 comps); Run-Length Scanline UF wins dense stripes at 4.72 ms (288.3 us/kpx, 1.64x faster than BFS 7.74 ms).

## 基准实验可视化
![Benchmark Scaling Chart](assets/benchmark.png)

## 真实优秀参照项目与差距分析
- **[OpenCV cv::connectedComponents (BBDT / SAUF / Spaghetti)](https://docs.opencv.org/4.x/d3/dc0/group__imgproc__shape.html)** — 差距分析：C++ decision-tree backends without pure-Python topology-crossover measurement.
- **[scikit-image measure.label](https://scikit-image.org/docs/stable/api/skimage.measure.html)** — 差距分析：Single scanline/UF implementation; does not contrast BFS/DFS/Two-Pass/RLE across percolation vs stripes.
- **[He et al. (2009) Fast Connected-Component Labeling](https://doi.org/10.1109/TIP.2009.2022921)** — 差距分析：Run-based CCL paper without pure-Python us/kpx scaling curves across density regimes.

## 独立审查与 V2 修复摘要
R1-R3 caught unguarded canonicalize([]) on empty grids, non-interleaved timing, and missing mean_components annotations; V2 guarded empty inputs, re-ran 3x5 interleaved benchmarks, added mean_components in panel titles, and visually verified benchmark.png.

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
