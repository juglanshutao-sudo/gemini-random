# k-means++ vs Forgy Random vs Farthest-First vs Uniform Range 12 种子聚类初始化对照实验

- **项目编号**：`kmeans-pp-vs-random-forgy-farthest-init-lab--gem98v4--p15`（批次 `20270101-gem-98v4` / 槽位 `P15`）
- **类别**：`D` — 探索性系统算法与鲁棒统计 12 种子对照实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名（只读子智能体独立审查）
- **当前阶段**：`V3`（已完成并复验）
- **官方实验结论**：`有条件成立`

## 简介与核心结果

12 种子配对 t 检验（K=8, df=11, t_crit=2.201）：k-means++ 在干净簇上显著优于 Forgy（SSE 2712.4 vs 8755.2, t=6.12；迭代 4.37 vs 8.88, t=8.35）与 Uniform（6064.6, t=6.38），在 12 个离群点污染下显著击败 Farthest-First（SSE 16017.3 vs 71678.3, t=10.34）；但补充检验 H5 显示干净无离群点工况下 Farthest-First（SSE 1417.5）显著优于 k-means++（t=-10.54）。官方结论：有条件成立。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史 1,552 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**：组织 3 名独立只读子智能体逐行审查源码、边界条件与实验设计。
- **V3**：响应 3 名独立评审（Reviewer A/B/C）：新增 H5_kpp_vs_farthest_clean 配对 t 检验（t=-10.54），并将官方结论由「成立」审慎修订为「有条件成立」（明确 k-means++ 强在综合鲁棒性与抗离群点，而无噪声分离簇上 Farthest-First SSE 更低）；12 种子复跑与视觉复验通过。

## 基准对比图

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [D. Arthur & S. Vassilvitskii (2007), k-means++: The Advantages of Careful Seeding, SODA 2007](https://theory.stanford.edu/~sergei/papers/kMeansPP-soda.pdf)
- [T. F. Gonzalez (1985), Clustering to Minimize the Maximum Intercluster Distance (Farthest-First), TCS](https://doi.org/10.1016/0304-3975(85)90224-5)
- [S. P. Lloyd (1982), Least Squares Quantization in PCM, IEEE Trans. Information Theory](https://doi.org/10.1109/TIT.1982.1056489)
