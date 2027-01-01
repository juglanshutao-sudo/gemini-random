# Karatsuba vs 竖式乘法 vs Toom-3 大整数乘法交叉点探索评测

- **批次 / 槽位**：`20270101-gem-83f8` / `P13`
- **分类**：Cat D | **探索项目**：是 | **真实需求证据**：否 | **独立评审**：3 名
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

12 种子（64/192/512/1024 十进制位，BASE=10000，Karatsuba cutoff=8）纯 Python 大整数乘法交叉点探索实验，官方结论「已否证」：小规模 64 位下竖式显著快于 Karatsuba（0.021 ms vs 0.029 ms, t=-12.478）；交叉点出现在约 512 位（1.248 ms vs 1.246 ms, 1.002×）；在 1024 位下 Karatsuba 虽显著快于竖式（3.846 ms vs 5.25 ms, 1.365×, t=20.96），但未达到预注册的 ≥1.5× 加速判据，按严格证伪标准诚实判定「已否证」。

## 探索实验结论（官方标签：已否证）

- 详细 12 种子统计数据见 `results.json`（配对双侧 $t$ 检验，$df=11, t_{crit}=2.201$）。
- 基准对比图：

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 3 名独立评审员开展代码、实验与安全审查。
- **V3**：三名独立评审（Reviewer-A/B/C）检出 V1 cutoff=24 导致 L=16 未实际递归且 small_sb_wins 使用舍入后 <= 比较 → V3 将 cutoff 降至 8、改用未舍入均值与显著性判定、增加随机顺序/中位数计时/误差棒并显式说明 Toom-3 纯 Python 转换开销；实测 1024 位加速比 1.365× < 1.5× 预设阈值，诚实输出「已否证」。

## 参考资料

- [Karatsuba & Ofman (1962) — Multiplication of Many-Digital Numbers by Automatic Computers](https://en.wikipedia.org/wiki/Karatsuba_algorithm)
- [Bodrato (2007) — Towards Optimal Toom-Cook Multiplication for Univariate and Multivariate Polynomials](https://bodrato.it/papers/#WAIFI2007)
- [GMP Manual — Multiplication Algorithms & Thresholds](https://gmplib.org/manual/Multiplication-Algorithms)
