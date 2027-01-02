# P12 · 二维几何多重网格 V-Cycle vs 最优红黑 SOR / Gauss-Seidel / 加权 Jacobi 网格无关收敛探索实验

- **项目 ID**: `multigrid-vcycle-vs-sor-gauss-seidel-jacobi-lab--gem113k0--p12`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `D` — 探索研发与对照实验
- **入口文件**: `experiment.py`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `3`
- **探索研发官方结论**: `成立`

## 项目简介

12 种子对照实验（17×17、33×33、65×65 三档网格，等计算量 ~80 WU：12 次 V-Cycle vs 80 次光滑器迭代，df=11）：Multigrid-V 在三档网格均实现 13.56–14.69 数量级残差下降（网格加密几乎不退化），在 65×65 网格上以 -13.559 压倒性击败最优 RB-SOR(-1.779, t=-89.28)、Gauss-Seidel(-0.187, t=-436.22) 与 Weighted-Jacobi(-0.165, t=-312.13)。官方结论：成立。

## 探索实验图表与复现结果

![Benchmark Plot](benchmark_plot.png)

运行 `python3 experiment.py` 可逐字节复现 `results.json`（已通过 `PYTHONHASHSEED=0` 与 `PYTHONHASHSEED=42` 跨进程确定性校验）。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 3 名独立评审（A/B/C）全部复现验证成立，建议 restrict_fw 增加网格尺寸奇偶守卫、光滑器迭代由 64 升至 80 以保守对齐 V-Cycle 残差/插值开销，并统一柱状图标注为两位小数。
- **V3**: 加入 restrict_fw 尺寸断言、光滑器预算提至 80 WU 并统一两位小数标签；复跑跨进程 100% 确定性通过，图表视觉清晰，结论稳健维持「成立」。

## 权威参照（≥3）

- [Briggs, W. L., Henson, V. E. & McCormick, S. F. (2000) — A Multigrid Tutorial (2nd ed., SIAM)](https://epubs.siam.org/doi/book/10.1137/1.9780898719505)
- [Trottenberg, U., Oosterlee, C. W. & Schüller, A. (2001) — Multigrid (Academic Press)](https://www.sciencedirect.com/book/9780127010700/multigrid)
- [Saad, Y. (2003) — Iterative Methods for Sparse Linear Systems (2nd ed., SIAM)](https://epubs.siam.org/doi/book/10.1137/1.9780898718003)
