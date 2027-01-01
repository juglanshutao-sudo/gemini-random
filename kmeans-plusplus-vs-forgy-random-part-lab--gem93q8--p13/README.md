# K-Means++ vs Forgy vs Random-Partition 聚类初始化收敛与 SSE 对照实验

- **项目编号**：`kmeans-plusplus-vs-forgy-random-part-lab--gem93q8--p13`（批次 `20270101-gem-93q8` / 槽位 `P13`）
- **类别**：`D` — 探索性算法与系统基准实验
- **入口文件**：`experiment.py`
- **独立评审数**：3 名独立只读子智能体评审
- **官方实验结论**：`有条件成立`
- **状态**：已完成（V3 复验通过）

## 项目简介

12 种子配对 t 检验（df=11, t_crit=2.201）：K-Means++ 在不均衡多尺度 R2（SSE 降幅 87.0%, t=-5.83）与高 K 链状 R3（SSE 降幅 47.8%, t=-2.52）显著优于 Forgy 与 RandomPart（2/3 场景 p<0.05），但在各向同性 R1 中不显著；官方结论：有条件成立。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 3 名独立子智能体逐行代码与实验评审。
- **V3**：响应 3 名独立评审（A/B/C）：将 Panel 1 对数坐标误差棒由易裁切的对称 mean±SD 改为中位数 + 非对称四分位距 (IQR)，并在 Panel 3 柱顶显式标注 * p<0.05 与 n.s.。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [D. Arthur & S. Vassilvitskii, k-means++: The Advantages of Careful Seeding (SODA 2007)](https://theory.stanford.edu/~sergei/papers/kMeansPP-soda.pdf)
- [S. P. Lloyd, Least Squares Quantization in PCM (IEEE Trans. Info. Theory, 1982)](https://ieeexplore.ieee.org/document/1056489)
- [M. E. Celebi, H. A. Kingravi, P. A. Vela, A Comparative Study of Efficient Initialization Methods for the K-Means Clustering Algorithm (ESWA, 2013)](https://arxiv.org/abs/1209.1960)
