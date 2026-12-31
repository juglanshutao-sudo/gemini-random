# P15 · Fibonacci 查找 vs 二分 / 三分 / 分块跳跃查找探索实验

- **项目 ID**：`fibonacci-vs-binary-ternary-search-lab--gem71t5--p15`
- **所属批次**：`20261231-gem-71t5`（阶段 `V3 已完成`）
- **类别**：D · 探索性算法基准、可证伪假设与统计实验
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方结论**：`有条件成立`

## 项目简介

探索研发项目（N=10,000，2500 次查询/种子，12 种子，df=11 配对 t 检验）：检验 Fibonacci 非对称 0.382 切分相对二分、三分与分块跳跃查找的比较次数边界。实测 R1/R2 均匀查询中二分查找更省（23.70 vs 24.69, t=+36.23；未命中 26.72 vs 28.31, t=+86.15）；但在 R3 前部偏斜（Top 2% 指数分布）下 Fibonacci 仅需 20.60 次，显著少于二分（23.76, t=-123.76）、三分（24.43）与跳跃查找（80.79）。官方结论：有条件成立。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,120 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能、自测脚本或多基线实验实现与首轮验证。
- **V2**：3 名独立评审员（A/B/C）验证统计与图表准确，评审员 B 指出 jump_search 线性扫描内层 if arr[i] > target 分支未计入 comps += 1，低估了跳跃查找比较次数。
- **V3**：补齐 jump_search 内层比较计数（R1/R2/R3 跳跃查找均值修正为 150.41 / 151.43 / 80.79），重跑 12 种子并人工视觉确认更新后的 benchmark_plot.png 清晰无重叠；官方结论保持「有条件成立」。

## 权威参照

- [Kiefer, J. (1953) — Sequential Minimax Search for a Maximum, Proc. AMS 4(3), 502–506](https://doi.org/10.1090/S0002-9939-1953-0055639-3)
- [Ferguson, D. E. (1960) — Fibonaccian Searching, Communications of the ACM 3(12), 648](https://doi.org/10.1145/367487.367496)
- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching (2nd ed.), §6.2.1](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
