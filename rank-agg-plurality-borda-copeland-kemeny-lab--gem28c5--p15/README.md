# 排序聚合与社会选择规则（Plurality / Borda / Copeland / Kemeny-Young）抗克隆操纵 12 种子实证研究

- **项目 ID**：`rank-agg-plurality-borda-copeland-kemeny-lab--gem28c5--p15`
- **所属批次**：`20261230-gem-28c5`（槽位 `P15`）
- **类别**：`E` — 探索性多基线 12 种子科学实验研究
- **状态**：已完成（V3，独立评审数：3）
- **入口文件**：`experiment.py`

## 简介

探索性 12 种子（2801–2812）社会选择与排序聚合基准（M=6 候选人、V=61 选民），对比 Plurality、Borda、Copeland 与精确遍历 6!=720 排列的 Kemeny-Young 在 Mallows 噪声排序恢复与 34-vs-27 克隆操纵攻击下的表现与耗时权衡。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **复现图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 3 名独立只读评审员代码与方法学审计。
- **V3**：3 名独立评审 MINOR 已全量修复并重跑复验：将克隆攻击分布改为严格确定性 34-vs-27 多数派拆分确保 12/12 种子均由候选人 0 担任真实 Condorcet 胜者。Mallows 下 Kemeny/Borda τ=1.000 优于 Plurality 0.9889（H1 成立）；克隆攻击下 Copeland/Kemeny 命中率 100.0% 碾压 Borda 0.0%（H2 成立）；Kemeny 耗时 0.780ms 慢于 Borda 0.018ms（H3 否证），诚实结论：部分成立。

## 快速运行与复现

```bash
python3 experiment.py --self-test && python3 experiment.py
```

## 权威参照（≥ 3 个）

- [Young, H. P. (1988). Condorcet's Theory of Voting. American Political Science Review, 82(4), 1231-1244.](https://doi.org/10.2307/1961757)
- [Tideman, T. N. (1987). Independence of clones as a criterion for voting rules. Social Choice and Welfare, 4(3), 185-206.](https://doi.org/10.1007/BF00433944)
- [Kemeny-Young method — Wikipedia](https://en.wikipedia.org/wiki/Kemeny%E2%80%93Young_method)
