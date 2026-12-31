# BNDM 位并行字符串匹配 vs BMH / KMP / Naive 字符探测数探索实验

- **项目 ID**：`bndm-bitparallel-vs-kmp-bmh-naive-string-lab--gem73v7--p13`
- **批次 / 槽位**：`20261231-gem-73v7` / `P13`
- **分类**：D · 探索性算法与系统科学基准实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名
- **官方实验结论**：`有条件成立`

## 项目简介与实测结果

12 种子（7341–7352, 全匹配位置集合完全一致断言）字符串匹配探索实验：BNDM 在 dna_4char（5.29k vs BMH 12.40k, t=-7.271）与 periodic_adversarial（29.94k vs BMH 446.05k, t=-2283.488; vs KMP 32.17k, t=-59.286）下显著少于基线；在 ascii_random 下 BMH（2.44k）略优于 BNDM（2.67k, t=+17.078）。官方结论：有条件成立（2/3 工况胜出）。

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C 全部 PASS）：核验位掩码构造、窗口跳跃逻辑、12 种子探测计数与配对 t 检验准确，图表整洁；评审员补充指出在周期对抗文本下 BNDM 虽字符探测数略低于 KMP，但 Python 解释器下 KMP 挂钟耗时反而快约 2.6 倍。
- **V3**：在 README 与元数据中如实记录字符探测数与 Python 挂钟时间之间的差异边界，完成归档。

## 权威参照（≥ 3 项）

- [Navarro, G. & Raffinot, M. (1998) — A Bit-Parallel Approach to Suffix Automata: Fast Extended String Matching (BNDM), CPM 1998](https://link.springer.com/chapter/10.1007/BFb0030778)
- [Horspool, R. N. (1980) — Practical Fast Searching in Strings, Software: Practice and Experience](https://onlinelibrary.wiley.com/doi/abs/10.1002/spe.4380100608)
- [Knuth, D. E., Morris, J. H., & Pratt, V. R. (1977) — Fast Pattern Matching in Strings, SIAM J. Comput.](https://epubs.siam.org/doi/10.1137/0206024)
