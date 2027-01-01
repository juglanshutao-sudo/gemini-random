# Geohash 九宫格前缀索引 vs Point Quadtree 与暴力半径检索对照实验

- **项目编号**：`geohash-prefix-vs-quadtree-grid-bruteforce-lab--gem89l4--p13`（Batch `20270101-gem-89l4` / 槽位 `P13`）
- **类别**：D — 探索研发与对照基准实验室
- **当前阶段**：`V3`（已完成，独立评审：3 名）
- **入口文件**：`experiment.py`

## 概述
12 种子跨赤道/本初子午线混合聚类地理半径检索对照实验（N=4,000 点，100 次查询，100% 精确召回校验，df=11, t_crit=2.201）：Geohash 9-Cell 将平均候选扫描数由暴力法的 4000.0 降至 26.56（削减 99.34%，t=4477.01）；但因纯 Python 比特位编码与 9 格查表开销，其总耗时（10.78 ms = 构建 8.36 ms + 查询 2.42 ms）显著慢于内存 Point Quadtree（3.47 ms = 构建 3.04 ms + 查询 0.44 ms，t=-44.70）。官方结论：部分成立。

## 探索研发结论与图表
- **官方结论标签**：`部分成立`
- **实验方法**：12 独立随机种子（`101..112`），双侧配对 t 检验（`df=11, t_crit=2.201`），完整原始聚合数据见 `results.json`。
- **对比图表**：见同目录 `benchmark_plot.png`（已通过视觉核验，无文字重叠或截断）。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 3 名独立只读子智能体评审。
- **V3**：根据 3 名独立评审意见，在 results.json 中拆分 build_ms 与 query_ms，补充 Quadtree vs Geohash 候选数配对 t 检验及查询半径小于 Geohash 单元宽度的不变量断言，重跑 12 种子并视觉复验图表。

## 参考资料
- [Niemeyer, G. (2008) — Geohash Spatial Encoding Specification](https://en.wikipedia.org/wiki/Geohash)
- [Finkel, R. A. & Bentley, J. L. (1974) — Quad Trees: A Data Structure for Retrieval on Composite Keys, Acta Informatica 4: 1-9](https://doi.org/10.1007/BF00288933)
- [Fox, A., Eichelberger, C., Hughes, J. & Lyon, S. (2013) — Spatio-temporal Indexing in Non-relational Distributed Databases, IEEE BigData 2013](https://doi.org/10.1109/BigData.2013.6691586)
