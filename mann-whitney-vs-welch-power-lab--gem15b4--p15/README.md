# Exploratory Lab: Two-Sample Hypothesis Testing (Student t vs Welch t vs Mann-Whitney U vs Permutation)

- **项目编号**：`mann-whitney-vs-welch-power-lab--gem15b4--p15`（批次 `20261230-gem-15b4` / 槽位 `P15`）
- **分类**：E · 探索研发与对照实验
- **状态**：已完成（V3，独立评审数：3）
- **入口文件**：`rank_vs_ttest_lab.py`

## 简介
12-seed × 500-trial Monte Carlo hypothesis-testing benchmark comparing Student pooled t, Welch t, Mann-Whitney U, and 200-shuffle Permutation test. Under heavy-tailed t(df=2) shift δ=1.0, MWU reaches 74.72% power (at the 75% boundary, +30.40 pp over Welch's 44.32%). Under heteroscedastic null (n1=45 σ=1, n2=15 σ=4), Student t inflates Type-I to 22.90% while Welch uniquely stays calibrated at 4.85% (MWU=13.98%, Perm=22.47%). Unanimous 3/3 verdict: 有条件成立.

## 探索研发结论
- **官方结论标签**：`有条件成立`（3 名独立评审全票一致）
- **结果文件**：`results.json`、`benchmark_plot.png`（已视觉检查）

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 3 名独立只读子智能体评审。
- **V3**：Restored full preregistered 500 trials/seed and n_perm=200 via vectorized Monte Carlo permutations, and explicitly logged Mann-Whitney U (13.98%) and Permutation (22.47%) heteroscedastic Type-I inflation in derived metrics; 3/3 unanimous verdict: 有条件成立.

## 权威参考
- [Welch, B. L. (1947) The Generalization of 'Student's' Problem when Several Different Population Variances are Involved — Biometrika](https://doi.org/10.1093/biomet/34.1-2.28)
- [Mann, H. B. & Whitney, D. R. (1947) On a Test of Whether One of Two Random Variables is Stochastically Larger — Ann. Math. Stat.](https://doi.org/10.1214/aoms/1177730491)
- [Zimmerman, D. W. (2004) A Note on Preliminary Tests of Equality of Variances — British J. Math. Stat. Psych.](https://doi.org/10.1348/000711004849222)
