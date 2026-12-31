# Sunday Quick-Search vs BMH、KMP 与 Rabin-Karp 精确串匹配探索实验

- **项目编号**：`sunday-search-vs-kmp-bmh-rabinkarp-string-lab--gem54z6--p13`
- **所属批次**：`20261231-gem-54z6`（槽位 `P13`）
- **分类**：D · 探索研发与多基线统计基准实验
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`3`
- **入口文件**：`experiment.py`

## 项目简介

在 ASCII (|Σ|=64)、DNA (|Σ|=4) 与对抗周期二元串（99% 'a' / 1% 'b', m=16）3 工况 × 12 种子上验证匹配位置与 str.find 100% 一致并统计字符比较开销。官方结论：有条件成立（ASCII 上 Sunday 0.072 次/字符显著优于 BMH 0.075 [t=-18.11] 与 KMP 1.016 [t=-2267.91]；DNA 上对 BMH 优势收窄至不显著 [t=-1.989, sig=False]；对抗周期串上 Sunday 自左向右扫描退化至 7.485 次/字符，显著劣于 KMP 1.859 [t=+547.39] 与自右向左即时失配的 BMH 0.999 [t=+471.16]）。

## 官方探索结论

- **结论标签**：`有条件成立`
- **多基线与图表**：见同目录 `results.json` 与 `benchmark_plot.png`。

## 验证与复测结果

- 12 种子 df=11，全匹配位置断言等于 str.find：ASCII t(Sun-BMH)=-18.1138; DNA t(Sun-BMH)=-1.9887 (sig=False); Adversarial t(Sun-KMP)=+547.3912。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 3 名独立只读评审员进行源码、边界与统计审计。
- **V3**：采纳独立评审员 A/B/C 意见：将 H3 文档注释与实测 99% 'a'/1% 'b' 数据精确对齐（明确指出仅 Sunday 退化而 BMH 凭自右向左扫描保持 O(n)）、移除 sunday_search 对 set(text) 的冗余表初始化，并为 benchmark_plot.png 补齐 ±1 std 误差线并视觉复验。

## 权威参照

- [Sunday, D. M. (1990) — A Very Fast Substring Search Algorithm, CACM 33(8)](https://doi.org/10.1145/79173.79184)
- [Horspool, R. N. (1980) — Practical Fast Searching in Strings, Software: Practice and Experience 10(6)](https://doi.org/10.1002/spe.4380100608)
- [Knuth, D. E., Morris, J. H., & Pratt, V. R. (1977) — Fast Pattern Matching in Strings, SIAM J. Comput. 6(2)](https://doi.org/10.1137/0206024)
