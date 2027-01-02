# Walker Alias 别名法 vs 二分 CDF、线性扫描与拒绝采样离散分布基准实验

- **项目 ID**: `walker-alias-vs-binary-cdf-linear-sampling-lab--gem114m1--p11`
- **所属批次**: `20270102-gem-114m1`（槽位 `P11`）
- **分类**: D. 探索研发与对照基准实验室
- **当前状态**: 已完成（`V3`，独立评审 3 份）

## 简介与核心验证

12 种子可复现实验（TVD<0.01 分布一致性校验，df=11, t_crit=2.201）：在 K=512、M=24,000 高频采样区，Walker Alias（4.75 ms）显著快于线性 CDF（30.62 ms，t=7.89）和拒绝采样（464.21 ms），但与 C 实现的 Python bisect 二分 CDF（4.79 ms，t=0.07）基本持平；在 40× 重建 M=25 单次采样区，Alias O(K) 建表开销导致其显著慢于二分 CDF（6.48 ms vs 1.41 ms，t=-9.65）。官方结论：部分成立。

## 探索实验与官方结论

- **官方结论标签**：`部分成立`
- **实验协议**：12 组固定随机种子、多基线对照、双侧配对 $t$ 检验（$\text{df}=11, t_{\text{crit}}=2.201$）、3 次中位数防抖计时与结果持久化至 `results.json`。
- **独立评审**：3 名独立只读子智能体评审完成代码、方法学与图表视觉复验。

![Benchmark Plot](benchmark_plot.png)

## 运行与验证

```bash
python3 experiment.py
```

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 3 名独立只读子智能体评审。
- **V3**: 综合 3 名独立评审意见：在 verify_distribution 中补齐 linear_cdf TVD 校验、加入预热与 3 次中位数计时、将 Panel C 扩展为全 12 种子带误差棒曲线并加入非负误差棒保护，重跑并视觉复验图表无重叠，官方结论维持「部分成立」。

## 权威参照

- [Walker, A. J. (1977) — An Efficient Method for Generating Discrete Random Variables with General Distributions, ACM TOMS 3(3): 253–256](https://doi.org/10.1145/355744.355749)
- [Vose, M. D. (1991) — A Linear Algorithm for Generating Random Numbers with a Given Distribution, IEEE TSE 17(9): 972–975](https://doi.org/10.1109/32.92917)
- [Keith Schwarz — Darts, Dice, and Coins: Sampling from a Discrete Distribution](https://www.keithschwarz.com/darts-dice-coins/)
