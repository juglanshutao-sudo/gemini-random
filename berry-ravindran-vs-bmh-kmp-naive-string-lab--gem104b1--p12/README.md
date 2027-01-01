# Berry-Ravindran 双字符跳跃串匹配 vs BMH/KMP/朴素算法 12 种子探索实验

- **项目 ID**：`berry-ravindran-vs-bmh-kmp-naive-string-lab--gem104b1--p12`
- **批次 / 槽位**：`20270102-gem-104b1` / `P12`
- **分类**：D · 探索研发与对照实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：3
- **官方结论标签**：`有条件成立`
- **基准可视化**：![benchmark_plot](benchmark_plot.png)


## 项目简介

12 种子（m=12，三种字母表规模）精确字符串匹配探索实验：在 DNA (|Σ|=4) 上 Berry-Ravindran (0.19 cmp/char) 较 BMH (0.39) 显著减少 50.8% 字符比较，在 ASCII (|Σ|=26) (0.08 vs 0.11) 显著减少 24.4%；但在 Binary (|Σ|=2) 上因高方差未对 BMH 达到 α=0.05 统计显著（同时记录 O(|Σ|²) 预处理表开销）。官方结论：有条件成立。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：3 名独立评审（A=PASS，B/C=MINOR_FIX）：算法与检验逻辑正确，指出左图柱顶标注与误差线重叠、右图标题略宽，建议在 results.json 明示 O(|Σ|²) 预处理开销。
- **V3 修复与复验**：将标注锚定至 m+s+0.035 并抬高 y 轴上限、精简右图标题字号并在 results.json 添加 preprocessing_note；重跑并视觉复查图表零重叠。

## 权威参照（≥3）

- [Berry, T. & Ravindran, S. (1999) — A Fast String Matching Algorithm and Experimental Results](https://www-igm.univ-mlv.fr/~lecroq/string/node13.html)
- [Horspool, R. N. (1980) — Practical Fast Searching in Strings (Software: Practice and Experience)](https://doi.org/10.1002/spe.4380100608)
- [Knuth, Morris & Pratt (1977) — Fast Pattern Matching in Strings (SIAM J. Comput.)](https://doi.org/10.1137/0206024)
