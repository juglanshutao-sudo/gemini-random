# Raita (1992) 字符串匹配 vs BMH / KMP / Naive 12 种子探索实验

- **项目编号**：`raita-string-vs-bmh-kmp-naive-search-lab--gem67p1--p13`（20261231-gem-67p1 / P13）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成，独立评审：3 名）

**官方实验结论**：`有条件成立`

## 项目简介

在 12 组独立随机种子（6741..6752，L=40,000, m=12）的 ASCII-64、DNA-4 与对抗周期串（95% 'a'）上对比 Raita(1992)（末-首-中三点预检）与 BMH、KMP、Naive 的字符比较次数。实测 ASCII-64 与 BMH 持平（t=+1.517 不显著）、DNA-4 显著领先全部基线（13,556.4 vs 14,224.6/49,824.8/53,427.8）、对抗周期串大幅胜 BMH（66,329.2 vs 293,678.4）但落后 KMP（40,881.0）。官方结论：有条件成立。

## 实测验证指标

- `ascii_64`: Raita `3,860.1` vs BMH `3,859.3` (`t=+1.517`, 不显著) / KMP `40,627.6` / Naive `40,780.9`
- `dna_4`: Raita `13,556.4` vs BMH `14,224.6` / KMP `49,824.8` / Naive `53,427.8`
- `adversarial_periodic`: Raita `66,329.2` vs BMH `293,678.4` / KMP `40,881.0` / Naive `57,279.4`
- **官方结论**：`有条件成立`

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）交叉评审：评审员 C 评 NEEDS_FIX（指出 benchmark_plot.png 中间子图 DNA-4 的 13.6k/14.2k 文字标签与误差棒帽檐重叠）；评审员 A 建议修正 m==2 时重复比较末字符及结论守卫补齐 significant 判断。
- **V3**：重构图表 y 轴上限与标签坐标（基于 v+e+0.025*ymax），经视觉复核确认零重叠；修复 raita_search m==2 分支与 verdict 显著性守卫，重跑 12 种子实验与 m=2 边界测试全过，结论保持「有条件成立」。

## 权威参考资料

- [Raita, T. (1992) — Tuning the Boyer-Moore-Horspool String Searching Algorithm, Software: Practice and Experience 22(10), 879–884](https://doi.org/10.1002/spe.4380221006)
- [Horspool, R. N. (1980) — Practical Fast Searching in Strings, Software: Practice and Experience 10(6), 501–506](https://doi.org/10.1002/spe.4380100608)
- [Knuth, D. E., Morris, J. H., & Pratt, V. R. (1977) — Fast Pattern Matching in Strings, SIAM J. Comput. 6(2), 323–350](https://doi.org/10.1137/0206024)
