# Crochemore-Perrin Two-Way vs BMH、KMP 与 Naive 精确字符串匹配探索实验

- **项目编号**：`twoway-crochemore-vs-bm-galil-kmp-lab--gem57c9--p15`（批次 `20261231-gem-57c9` · 槽位 `P15`）
- **分类**：D · 探索研发与多基线统计基准实验
- **阶段与状态**：`V3` · 已完成
- **独立评审**：3 名独立只读子智能体评审完成
- **官方结论标签**：`成立`

## 简介

在 3 类文本/模式工况（ASCII-26、DNA-4、Periodic-Binary 周期对抗串 'baaaaaaaaaaaaaaa'）× T=30,000, m=16 × 12 种子上对比 Crochemore-Perrin Two-Way（O(1) 空间）、Boyer-Moore-Horspool (BMH)、KMP 与 Naive（100% 匹配位置一致性校验）。官方结论：成立（ASCII-26 上 BMH 2886.8 显著优于 Two-Way 29222.5；Periodic-Binary 上 BMH 退化至 447777.8，而 Two-Way 仅 29992.1 且全工况严格满足 ≤ 2n 上界）。注：目录名保留 bm-galil 历史占位，实验实际基线为标准 BMH。

## 核心说明与复现

- 官方结论：**成立**（`T=30,000, m=16`, 12 种子, `df=11, t_crit=2.201`）。
- 命名透明说明：本目录路径保留协调登记时的 `bm-galil` 标识，但实验代码实际对比的 Boyer-Moore 家族基线为标准 **Boyer-Moore-Horspool (BMH)**（未启用 Galil 线性化规则），旨在直接凸显无坏字符线性护栏时在周期对抗串上的最坏退化行为。
- 关键实测（均值字符比较次数）：
  - `ASCII-26`：BMH `2886.8` ≪ Two-Way `29222.5` < KMP `31134.7` < Naive `31471.9`。
  - `DNA-4`：BMH `12189.0` < Two-Way `28095.7` < KMP `37332.1` < Naive `40253.7`。
  - `Periodic-Binary`（模式 `baaaaaaaaaaaaaaa`）：Two-Way `29992.1` ≈ KMP `30000.0` ≪ BMH `447777.8`（全工况严格满足 `Two-Way ≤ 2n = 60,000`）。
- 复现命令：`python3 experiment.py`

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 3 名独立只读评审员审阅。
- **V3**：采纳独立评审员 A/B/C 意见：为 `bmh_search`、`kmp_search`、`naive_search` 补齐 `m == 0 or m > n` 边界护栏与 `two_way_search` 对齐；将对数坐标柱顶数值标签上移至 `(mean + std) * 1.09` 消除与误差棒须线碰撞；透明披露目录 slug 中的 `bm-galil` 实际实现为标准 BMH（无 Galil 规则）；复跑 12 种子并视觉复验图表通过。

## 参考资料

- [Crochemore, M. & Perrin, D. (1991) — Two-Way String-Matching, Journal of the ACM 38(3)](https://doi.org/10.1145/116825.116845)
- [Horspool, R. N. (1980) — Practical fast searching in strings, Software: Practice and Experience 10(6)](https://doi.org/10.1002/spe.4380100608)
- [Knuth, D. E., Morris, J. H. & Pratt, V. R. (1977) — Fast Pattern Matching in Strings, SIAM Journal on Computing 6(2)](https://doi.org/10.1137/0206024)
