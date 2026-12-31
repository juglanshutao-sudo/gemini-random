# K-Min Values (KMV) vs HyperLogLog / Linear Counting 等内存基数估计 12 种子探索实验

- **项目编号**: `k-min-values-vs-hyperloglog-linear-exact-card-lab--gem68q2--p13`（批次 `20261231-gem-68q2` · 槽位 `P13`）
- **类别**: D · 探索研发与多基线算法实证实验室
- **入口文件**: `experiment.py`
- **探索研发**: 是（官方结论：**已否证**）
- **真实需求证据**: 否
- **独立评审人数**: 3 名（真实独立子智能体代码与数据核验）

## 项目简介

在严格等内存 2,048 B 预算（KMV k=256×64-bit、HLL m=2,048×8-bit、LinearCounting 16,384 bits）及 12 组独立随机种子（100..111）上跨 N=500/5,000/50,000 实测基数估计相对误差。实验清晰否证 KMV 在 N=50,000 高基数下的精度假设：KMV 相对误差高达 6.18%，显著劣于 LinearCounting（0.85%，t=3.2241）与 HyperLogLog（1.51%，t=2.8961），误差比值达 4.104x（>2.0x 失败判据）。官方结论：已否证。

## 实证图表

![Benchmark Plot](benchmark_plot.png)

完整 12 种子原始数据与配对 t 检验（`df=11, t_crit=2.201`）见同目录 `results.json`，复现命令：`python3 experiment.py`。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 三名独立评审员（A/B/C）评 PASS_WITH_FIXES / PASS：认可诚实否证结论与等字节预算设计，指出存在未使用的 hashlib/struct 导入、注释 1.4x 应为 1.33x，且左子图在 N=5,000 处误差棒略有重叠。
- **V3**: 清除未使用的 hashlib/struct 导入、修正 1.33x 注释，并在左子图增加 ±0.07 水平抖动彻底消除误差棒重叠；重新运行 12 种子实验并视觉复检 benchmark_plot.png，确认官方结论（已否证）与图表完全过关。

## 权威参考资料

- [Beyer, K. et al. (2007) — On Synopses for Distinct-Value Estimation Under Multiset Operations (KMV), ACM SIGMOD 2007](https://doi.org/10.1145/1247480.1247504)
- [Flajolet, P. et al. (2007) — HyperLogLog: The Analysis of a Near-Optimal Cardinality Estimation Algorithm, DMTCS / AofA 2007](https://doi.org/10.46298/dmtcs.3545)
- [Whang, K.-Y. et al. (1990) — A Linear-Time Probabilistic Counting Algorithm for Database Applications, ACM TODS 15(2), 208–229](https://doi.org/10.1145/78922.78925)
