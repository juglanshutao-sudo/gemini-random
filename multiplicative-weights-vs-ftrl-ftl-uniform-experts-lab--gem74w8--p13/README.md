# P13 · Multiplicative Weights (Hedge) vs FTRL-L2 / FTL / Uniform 在线专家遗憾探索实验

- **项目 ID**：`multiplicative-weights-vs-ftrl-ftl-uniform-experts-lab--gem74w8--p13`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：D · 探索性算法与系统科学基准实验
- **状态**：已完成（V3）
- **独立评审人数**：3 名
- **入口文件**：`experiment.py`
- **官方结论标签**：`部分成立`

## 项目简介

12 种子（K=12 专家, T=600 轮, df=11, t_crit=2.201）在线学习外部遗憾对照实验：在 R1 随机独立同分布（28.89 vs FTRL 13.78 / FTL 3.094 / Uniform 195.92）与 R2 切换漂移（24.15 vs 12.20 / 4.52 / 63.35）下 FTL 遗憾最低；在 R3 对抗交替损失下 FTL 崩塌至 300.02 线性遗憾，而 MWU（23.46）显著击败 FTL 与 Uniform（t=-37638/-367）但仍次于最优正则化 FTRL-L2（11.52, t=+1921.9）。官方结论：部分成立（0/3 全胜，1/3 胜 ≥2 基线）。

## 基准实验图表

![Benchmark Plot](./benchmark_plot.png)

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：3 名独立评审员（A: PASS; B/C: PASS_WITH_MINOR）：肯定诚实得出“部分成立”结论而非强行调参偏袒 MWU，验证对抗交替下 FTL 线性遗憾 300.02 符合理论预期；建议改为动态 ylim 并在标题补充 df=11, t_crit=2.201。
4. **V3（修复与复验）**：将图表 ylim 改为动态 1.15 倍留白并在标题加入 df=11, t_crit=2.201，重跑实验并视觉验收。

## 运行方式

运行 `python3 experiment.py` 复现 12 种子在线学习专家遗憾实验并生成 `results.json` 与 `benchmark_plot.png`。

## 权威参考资料

- [Arora, S., Hazan, E. & Kale, S. (2012) — The Multiplicative Weights Update Method: a Meta-Algorithm and Applications, Theory of Computing 8(6)](https://theoryofcomputing.org/articles/v008a006/)
- [Freund, Y. & Schapire, R. E. (1997) — A Decision-Theoretic Generalization of On-Line Learning (Hedge), JCSS 55(1)](https://www.sciencedirect.com/science/article/pii/S002200009791504X)
- [Hazan, E. (2016) — Introduction to Online Convex Optimization](https://arxiv.org/abs/1909.05207)
