# Brent 指数步长 vs Floyd 龟兔赛跑 vs HashSet 环检测算法探索评测

- **批次 / 槽位**：`20270101-gem-83f8` / `P12`
- **分类**：Cat D | **探索项目**：是 | **真实需求证据**：否 | **独立评审**：3 名
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

12 种子三类 ρ-图拓扑（短尾长环/均衡/长尾短环）多基线环检测探索评测，官方结论「有条件成立」：在 O(1) 额外空间下，Brent 相对 Floyd 显著减少 f(x) 求值次数 13.94% / 17.85% / 30.08%（t=10.412 / 4.572 / 12.460，仅长尾短环越过 ≥20% 预设阈值）；但 V3 持久化墙钟配对检验诚实揭示：当 f(x) 为廉价数组索引时，Brent 因额外分支开销反而比 Floyd 慢 1.137×–1.368×（t=-4.552..-5.930），仅在昂贵 f(x)（如密码学哈希/Pollard's rho）下优势才转化为墙钟加速。

## 探索实验结论（官方标签：有条件成立）

- 详细 12 种子统计数据见 `results.json`（配对双侧 $t$ 检验，$df=11, t_{crit}=2.201$）。
- 基准对比图：

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 3 名独立评审员开展代码、实验与安全审查。
- **V3**：三名独立评审（Reviewer-A/B/C）指出 V1 计算了墙钟 t 值但未写入 results.json 且图表未呈现墙钟反超现象 → V3 已持久化 paired_t_ms、sig_ms、brent_vs_floyd_ms_ratio，增加随机顺序与中位数计时，并升级为求值次数+墙钟耗时双子图（含误差棒），诚实记录廉价 f(x) 下墙钟开销，官方结论「有条件成立」。

## 参考资料

- [Brent (1980) — An Improved Monte Carlo Factorization Algorithm (BIT Numerical Mathematics)](https://link.springer.com/article/10.1007/BF01933190)
- [Knuth — The Art of Computer Programming, Vol. 2 (Exercise 3.1.6: Cycle Detection)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Wikipedia — Cycle Detection (Floyd & Brent Algorithms)](https://en.wikipedia.org/wiki/Cycle_detection)
