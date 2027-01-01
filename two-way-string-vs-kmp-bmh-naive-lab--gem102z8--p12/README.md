# 字符串匹配算法（Crochemore-Perrin Two-Way vs KMP vs BMH vs Naive）12 种子对照实验

- **批次编号**：`20270102-gem-102z8`（`P12` / `gem102z8`）
- **项目目录**：`two-way-string-vs-kmp-bmh-naive-lab--gem102z8--p12`
- **分类**：`D` — 探索研发与对照实验
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **当前阶段**：`V3`（已完成）
- **官方结论标签**：`有条件成立`

## 项目简介

12 种子（ASCII-64、DNA-4、周期对抗 periodic_adv）探索实验：验证 O(1) 额外空间的 Two-Way 算法能否在比较次数与壁钟耗时上同时击败 KMP 与 BMH。实测 Two-Way 在周期对抗上以 11,983 次比较 / 0.574 ms 碾压 BMH（473,763 次 / 22.527 ms，t=−132.56），且全场景比较数显著少于 KMP；但在 ASCII-64 与 DNA-4 随机文本上 BMH 借助坏字符跳跃快 2.4–17.4×。官方结论：有条件成立。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 3 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：综合 3 名独立评审（Reviewer-A/B/C）对齐 periodic_adv 文档字符串与实际对抗模式 pat='b'+'a'*39，将零方差 t_stat 改为 JSON 安全 null 并复验 12 种子结果，保持诚实结论“有条件成立”。

## 运行与复验方式

```bash
python3 experiment.py
```

## 权威参照（References）

- [Crochemore, M. & Perrin, D. (1991): Two-Way String-Matching (Journal of the ACM)](https://doi.org/10.1145/116825.116845)
- [Knuth, D. E., Morris, J. H. & Pratt, V. R. (1977): Fast Pattern Matching in Strings (SIAM J. Comput.)](https://doi.org/10.1137/0206024)
- [Horspool, R. N. (1980): Practical Fast Searching in Strings (Software: Practice and Experience)](https://doi.org/10.1002/spe.4380100608)
