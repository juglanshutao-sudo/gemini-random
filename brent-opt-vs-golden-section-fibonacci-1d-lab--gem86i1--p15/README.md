# Brent 一维抛物线插值优化 vs 黄金分割、斐波那契与三分搜索 12 种子探索实验室

- **项目编号**：`brent-opt-vs-golden-section-fibonacci-1d-lab--gem86i1--p15`（批次 `20270101-gem-86i1` / 槽位 `P15`）
- **分类**：D · 探索研发与对照基准实验室
- **状态**：已完成（V3）｜独立评审数：3
- **入口文件**：`run_experiment.py`

## 简介
在容差 1e-6、12 组随机极小点 x*∈[0.18, 0.82] 下对比四种无导数一维优化算法：光滑单峰上 Brent 仅需 8.1±0.3 次评估，较黄金分割 (30.0) 降 73.1%、较斐波那契 (28.0) 降 71.1% (t=+263.00)；非光滑 V 形尖点退化至 20.7±2.1 次（降幅 31.1%/26.2% < 40%）；平坦四次谷 (x-x*)⁴ 均值为 18.0±11.1 次（较斐波那契降 35.7% < 40% 且方差极大）。官方结论：有条件成立。

## 探索实验结论（12 独立种子，df=11，t_crit=2.201）
- **官方结论标签**：`有条件成立`
- **实验脚本**：`python3 run_experiment.py`
- **结果数据**：`experiment_results.json`

![基准对比图](benchmark_plot.png)

## V0–V3 迭代摘要
- **V0**：与历史 1,360 项零重叠查重并完成 `lab/coordination` 登记。
- **V1**：核心代码落地与自动化自测/基准验证通过。
- **V2**：完成 3 名独立只读评审。
- **V3**：根据 3 名独立评审意见补全真实 Fibonacci Search 基线、修正文档区间说明 [0.18, 0.82]、在 JSON 中增补 golden/fib 误差与 Brent 95% 置信区间，并重新出图与视觉验收。

## 权威参照（≥ 3 项）
- [Brent, R. P. (1973) — Algorithms for Minimization without Derivatives, Prentice-Hall](https://maths-people.anu.edu.au/~brent/pub/pub011.html)
- [Kiefer, J. (1953) — Sequential Minimax Search for a Maximum, Proc. AMS 4(3): 502–506](https://doi.org/10.1090/S0002-9939-1953-0055639-3)
- [Press, W. H. et al. (2007) — Numerical Recipes (3rd ed.), Section 10.3: Parabolic Interpolation and Brent's Method](https://numerical.recipes/)
