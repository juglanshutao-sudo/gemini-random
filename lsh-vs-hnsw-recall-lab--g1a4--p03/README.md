# P03 · LSH vs HNSW Recall Lab (`lsh-vs-hnsw-recall-lab--g1a4--p03`)

> 批次 `20261230-g1a4` · 类别：**G/F 基础系统与科研** · 标签：**探索研发** · 当前阶段：**V1（待独立三评审与V2–V3深化）**

## 1. 研究问题与可证伪假设
- **核心问题**：在从零实现的纯 NumPy ANN 索引（随机超平面 LSH、乘积量化 PQ、分层小世界图 HNSW）上，数据分布的内在维度与相对对比度（$RC_{10}$）如何决定 Recall@10 与距离计算量（NFE）帕累托前沿？
- **假设**：聚类分布下 HNSW 可以用不到暴力搜索 1/10 的距离计算达到 $>0.95$ Recall@10；而在高维均匀噪声（低 $RC_{10}$）下，HNSW 为维持高召回会急剧退化至接近线性扫描，同时距离比（`Ratio@10`）仍接近 1.0。

## 2. 优秀参照与差距对照
| 参照项目 | 链接 | 查看方式 | 借鉴能力 | 当前差距 |
| --- | --- | --- | --- | --- |
| VIBE | https://github.com/vector-index-bench/vibe | 文档与方法论 | 引入相对对比度 $RC_k$ 刻画查询难度 | 尚未接入真实 SIFT/GloVe 百万级数据集 |
| hnswlib | https://github.com/nmslib/hnswlib | 文档与参数契约 | 层 0 保留 $2M$ 连接、贪心下降+动态 `ef` | 未实现启发式邻域多样性剪枝（Alg. 4），将在 V2 补齐 |
| Faiss | https://github.com/facebookresearch/faiss | Indexes Wiki | LSH 汉明码与 PQ 非对称查表距离（ADC） | 未实现 IVF 粗量化倒排与 SIMD 加速 |

## 3. 实测结果摘要（V1，$N=1500, Q=100$）
- **Clustered $d=32$（$RC_{10}=2.564$）**：`HNSW(ef=20)` 达到 **Recall@10 = 0.960**，平均仅 **142.0 NFE**（**10.6x** 加速），远超 `LSH`（0.625）与 `PQ`（0.443）。
- **Uniform $d=128$（$RC_{10}=1.279$）**：`HNSW(ef=96)` 虽可达到 `0.980` 召回，但需 **1147.2 / 1500 NFE**（仅 **1.3x** 加速），证实高维均匀分布下的近线性退化；`HNSW(ef=20)` 召回 `0.684` 时 `Ratio@10 = 1.014`，印证等距集中现象。
- **研究结论标签**：**在声明范围内获得支持**。

## 4. 运行与复现
```bash
python3 src/ann_lab.py --out evidence/ann_benchmark.json
python3 src/plot_ann.py
python3 -m unittest tests/test_ann.py -v
```
