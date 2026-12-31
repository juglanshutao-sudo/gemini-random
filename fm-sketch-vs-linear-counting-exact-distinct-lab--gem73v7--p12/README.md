# Flajolet-Martin (PCSA) vs Linear Counting 与 KMV 等内存基数估计探索实验

- **项目 ID**：`fm-sketch-vs-linear-counting-exact-distinct-lab--gem73v7--p12`
- **批次 / 槽位**：`20261231-gem-73v7` / `P12`
- **分类**：D · 探索性算法与系统科学基准实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名
- **官方实验结论**：`有条件成立`

## 项目简介与实测结果

12 种子（7321–7332）严格等内存（256B）基数估计探索实验：在低/中基数（D=500/4000）下 Linear Counting（1.42%/1.73%）显著优于 FM-PCSA（8.31%/9.41%, t=+2.367/+3.780）；但在高基数（D=25000）下 2048-bit Linear Counting 12/12 种子全部位图饱和（误差 37.54% ± 0.0%），FM-PCSA 保持 8.05%（t=-19.100）。官方结论：有条件成立。

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B=PASS，C=NEEDS_FIX）：核验 256B 等内存统计与结论正确；评审员 C 指出 Panel 1 中 FM-PCSA 下误差棒越过 y=0 被裁剪，并建议在 results.json 中显式记录 Linear Counting 饱和种子数。
- **V3**：在 experiment.py 中对下误差棒实施 min(mean, std) 截断避免 y<0 裁剪，在 results.json 中新增 linear_counting_saturated_seeds 字段（低/中基数 0/12，高基数 12/12），重跑实验并通过视觉复验。

## 权威参照（≥ 3 项）

- [Flajolet, P. & Martin, G. N. (1985) — Probabilistic Counting Algorithms for Data Base Applications, JCSS 31(2)](https://algo.inria.fr/flajolet/Publications/FlMa85.pdf)
- [Whang, K.-Y., Vander-Zanden, B. T., & Taylor, H. M. (1990) — A Linear-Time Probabilistic Counting Algorithm for Database Applications, ACM TODS](https://dl.acm.org/doi/10.1145/78922.78925)
- [Bar-Yossef, Z. et al. (2002) — Counting Distinct Elements in a Data Stream (KMV), RANDOM 2002](https://link.springer.com/chapter/10.1007/3-540-45726-7_1)
