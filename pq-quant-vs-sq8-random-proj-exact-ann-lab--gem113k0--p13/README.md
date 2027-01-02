# P13 · 乘积量化 (PQ-64x) vs 标量量化 (SQ8-4x) / 随机投影 (RandProj-8x) / 精确 L2 检索探索实验

- **项目 ID**: `pq-quant-vs-sq8-random-proj-exact-ann-lab--gem113k0--p13`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `D` — 探索研发与对照实验
- **入口文件**: `experiment.py`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `3`
- **探索研发官方结论**: `部分成立`

## 项目简介

12 种子对照实验（N_DB=1200, D=64, Recall@10, df=11）：仅用 4 B/vec 载荷（+4096 B 共享码本）的 PQ-64x 在相关低秩子空间（0.4815 vs 0.1289, t=+44.27）与各向同性均匀分布（0.1783 vs 0.0419, t=+33.50）上显著优于 32 B/vec 的 RandProj-8x；但在高维高斯聚类上反而劣于 RandProj-8x（0.1435 vs 0.2131, t=-11.44），且三类分布均显著低于 64 B/vec 的 SQ8-4x（0.975–0.992）。官方结论：部分成立。

## 探索实验图表与复现结果

![Benchmark Plot](benchmark_plot.png)

运行 `python3 experiment.py` 可逐字节复现 `results.json`（已通过 `PYTHONHASHSEED=0` 与 `PYTHONHASHSEED=42` 跨进程确定性校验）。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 3 名独立评审（A/B/C）指出：hash(regime) 破坏跨进程确定性、kmeans_1d_block 命名易误导（实为 8D 块）且缺 k<=N 守卫、应透明标注 PQ 共享码本开销。
- **V3**: 改用确定性索引偏移、重命名为 kmeans_block 并加 k<=N 守卫，在 results.json 与图表标题透明列出单向量字节与共享码本开销；跨进程确定性复验通过，结论维持「部分成立」。

## 权威参照（≥3）

- [Jégou, H., Douze, M. & Schmid, C. (2011) — Product Quantization for Nearest Neighbor Search, IEEE TPAMI](https://doi.org/10.1109/TPAMI.2010.57)
- [Johnson, J., Douze, M. & Jégou, H. (2019) — Billion-Scale Similarity Search with GPUs (Faiss)](https://doi.org/10.1109/TBDATA.2019.2921572)
- [Dasgupta, S. & Gupta, A. (2003) — An Elementary Proof of a Theorem of Johnson and Lindenstrauss](https://doi.org/10.1002/rsa.10073)
