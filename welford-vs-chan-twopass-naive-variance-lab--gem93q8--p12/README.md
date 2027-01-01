# Welford vs Chan 分块归并 vs 两遍扫描与朴素方差数值稳定性对照实验

- **项目编号**：`welford-vs-chan-twopass-naive-variance-lab--gem93q8--p12`（批次 `20270101-gem-93q8` / 槽位 `P12`）
- **类别**：`D` — 探索性算法与系统基准实验
- **入口文件**：`experiment.py`
- **独立评审数**：3 名独立只读子智能体评审
- **官方实验结论**：`成立`
- **状态**：已完成（V3 复验通过）

## 项目简介

12 种子配对 t 检验（df=11, t_crit=2.201，基准 Decimal(prec=50)，25 次中位数计时）：在 1e8 高偏移 R2 场景下朴素方差有 7/12 种子出现负方差灾难抵消，而单遍 Welford（最大相对误差 1.37e-09, t=-63.71）与 Chan 分块归并（6.84e-10）均稳定低于 1e-6；官方结论：成立。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 3 名独立子智能体逐行代码与实验评审。
- **V3**：响应 3 名独立评审（A/B/C）：升级为 5 次预热 + 25 次 perf_counter_ns 中位数计时，修正 Panel 2 ylim(bottom=0)、在 Panel 3 显式标注 Naive 负方差频次 (7/12 var < 0)，并精确化 verdict_note 误差表述。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [B. P. Welford, Note on a Method for Calculating Corrected Sums of Squares and Products (Technometrics, 1962)](https://www.tandfonline.com/doi/abs/10.1080/00401706.1962.10490022)
- [T. F. Chan, G. H. Golub, R. J. LeVeque, Updating Formulae and a Pairwise Algorithm for Computing Sample Variances (STAN-CS-79-773, 1979)](http://i.stanford.edu/pub/cstr/reports/cs/tr/79/773/CS-TR-79-773.pdf)
- [D. E. Knuth, The Art of Computer Programming Vol. 2: Seminumerical Algorithms (3rd ed.)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
