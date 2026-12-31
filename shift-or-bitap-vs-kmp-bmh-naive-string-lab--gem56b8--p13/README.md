# Shift-Or (Bitap) 位并行串匹配 vs KMP、BMH 与朴素匹配探索实验

- **项目 ID**：`shift-or-bitap-vs-kmp-bmh-naive-string-lab--gem56b8--p13`
- **批次号**：`20261231-gem-56b8`（槽位 `P13`）
- **分类**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **状态**：已完成（V3，独立评审 3 份）

## 项目摘要

在 3 类 20,000 字符文本工况 × 12 种子上对比 Shift-Or (Bitap, m=16)、KMP、Boyer-Moore-Horspool 与朴素匹配（全部 100% 匹配位置一致）。官方结论：部分成立（对抗周期串 95% 'a' 中 Shift-Or 恒定 1.000 ops/char 远胜 KMP 1.605 与 Naive 11.224，但 BMH 凭借末端 'b' 坏字符满步跳跃仅需 0.9704 ops/char 反超 Shift-Or [t=+50.31]，H1 未完全成立；DNA 与 ASCII 随机文本中 BMH 分别以 0.390 与 0.051 ops/char 显著领先 [H2/H3 成立]）。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **复现命令**：`python3 experiment.py`（生成 `results.json` 与 `benchmark_plot.png`）

## V0–V3 迭代记录

- **V0**：完成历史 880 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 3 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 A/B/C 意见：为全部 4 个匹配函数补齐 m==0 空模式串边界护栏，诚实披露步骤计数口径（不含哈希表查表开销）并维持「部分成立」结论，复跑 12 种子完全复现。

## 权威参照（≥ 3 项）

- [Baeza-Yates, R. & Gonnet, G. H. (1992) — A New Approach to Text Searching (Shift-Or/Bitap), CACM 35(10)](https://doi.org/10.1145/135239.135243)
- [Horspool, R. N. (1980) — Practical Fast Searching in Strings, Software: Practice and Experience 10(6)](https://doi.org/10.1002/spe.4380100608)
- [Knuth, D. E., Morris, J. H. & Pratt, V. R. (1977) — Fast Pattern Matching in Strings, SIAM J. Comput. 6(2)](https://doi.org/10.1137/0206024)
