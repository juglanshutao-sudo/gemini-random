# 开放定址哈希探测（线性探测 vs 三角二次探测 vs 双重哈希）12 种子对照实验

- **项目 ID**：`linear-vs-quadratic-double-hashing-probe-lab--gem101y7--p11`
- **批次 / 槽位**：`20270102-gem-101y7` / `P11`
- **分类**：D · 探索研发与对照实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名
- **官方结论标签**：`有条件成立`

## 项目简介

12 种子（M=4096，α∈{0.50,0.70,0.85,0.92}，2000 次未命中查找 3 次中位计时）探索实验：验证双重哈希高负载探查降幅 ≥40% 且全负载壁钟耗时占优的复合假设。实测 α=0.92 时双重哈希减少 80.8% 未命中探查（t=11.91，df=11），但低负载下因 h2(k) 额外计算开销未能全负载击败线性探测（h1b_all=False）。官方结论：有条件成立。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 3 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：综合 3 名独立评审（Reviewer-A/B/C）加入预热轮次与 2000 次未命中 3 次中位计时降低抖动，补充 quadratic vs double 配对 t 检验、标准差误差棒与逐种子原始数组，保持诚实结论“有条件成立”。

## 权威参照（≥3）

- [Knuth, D. E. (1998): The Art of Computer Programming, Vol. 3 — Hashing (Sec. 6.4)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Cormen, T. H. et al. (2022): Introduction to Algorithms (CLRS 4th ed., Ch. 11 Open Addressing)](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Guibas, L. J. & Szemerédi, E. (1978): The Analysis of Double Hashing (JCSS)](https://doi.org/10.1016/0022-0000(78)90007-7)
