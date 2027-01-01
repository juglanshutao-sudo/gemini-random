# Atkin 筛 vs Eratosthenes / Sundaram / Mod-30 轮筛纯 Python 性能探索评测

- **项目编号**：`sieve-atkin-vs-eratosthenes-sundaram-wheel-lab--gem82e7--p13`
- **所属批次**：`20270101-gem-82e7`（槽位 `P13`，类别 `D`）
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`
- **独立评审人数**：3
- **官方结论**：`成立`

## 简介

12 次随机顺序试验（N=200,000，π(N)=17,984 精确一致）对照评测，官方结论「成立」：在纯 Python 解释器环境下，Atkin 筛（23.40ms）因二次型内层循环开销显著慢于 Mod-30 轮筛（2.26ms，快 10.3×）、Sundaram 筛（2.35ms，快 10.0×）与字节切片 Eratosthenes 筛（3.75ms，快 6.2×）。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 3 名独立评审员代码与实验审查。
- **V3**：Reviewer-A 检出致命缺陷（FAIL）：sieve_odd_wheel_mod30 在偶数上界（如 limit=10）因 size=(limit//2)+1 越界多返回奇素数且小 limit 下切片越界 → V3 已修正为 size=(limit+1)//2 并加 size>4 / size>12 守卫，完成 limit∈[0, 1000] 全量 1,001 点四筛精确一致穷举回归测试，并修正结论倍率措辞，图表视觉复检无重叠。

## 参考资料

- [Atkin & Bernstein (2004) — Prime Sieves Using Binary Quadratic Forms (Math. Comp. 73)](https://cr.yp.to/papers/primesieves-19990826.pdf)
- [Wikipedia — Sieve of Sundaram & Wheel Factorization](https://en.wikipedia.org/wiki/Sieve_of_Sundaram)
- [OEIS A000720 — Prime Counting Function π(n)](https://oeis.org/A000720)
