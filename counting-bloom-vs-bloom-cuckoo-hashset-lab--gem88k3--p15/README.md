# 4-bit 计数布隆过滤器 vs 标准布隆、8-bit Cuckoo 过滤器与精确集合动态删除探索实验

- **项目编号**：`counting-bloom-vs-bloom-cuckoo-hashset-lab--gem88k3--p15`
- **所属批次**：`20270101-gem-88k3` (`P15`)
- **类别**：D — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成，独立评审：3 名）

## 项目摘要

12 种子等比特预算（65,536 bits = 8 KB）动态删除负载对照实验（插入 2N 后删除 N，负查询含 20% 已删键 + 80% 未插键，df=11, t_crit=2.201）：4-bit CBF 与 8-bit Cuckoo 均实现 0 假阴性与 0 溢出/插入失败，显著击败无法删除的标准布隆（总体 FPR 20.00%–20.04%，其中已删键 100.0%、未插键 0.002%–0.044%，t=291–1225）；对比 Cuckoo 时，低负载 N=1024 下 CBF 占优（0.155% vs 0.402%, t=-9.059），中高负载 N=1536/2048 下 Cuckoo 显著反超（0.595% vs 0.747%, t=2.973；0.848% vs 2.122%, t=17.068）。官方结论：有条件成立。

## 探索实验与官方结论

- **官方结论标签**：`有条件成立`
- **独立评审数**：3 名
- **结果文件**：`results.json`、`benchmark_plot.png`

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 3 名独立只读子智能体评审。
- **V3**：根据 3 名独立评审意见完成 V3 修复：抬高左子图 y 轴上限并重排图例彻底消除对柱体的视觉遮挡；修正 20% 已删/80% 未插注释与 42.7 b/item 坐标标签；在 results.json 中拆分记录 bloom_deleted_fpr_pct、bloom_never_inserted_fpr_pct、cuckoo_false_negatives 与 cbf_overflows，重跑并视觉复验图表。

## 权威参考（≥3）

- [Fan, L., Cao, P., Almeida, J., & Broder, A. Z. (2000) — Summary Cache: A Scalable Wide-Area Web Cache Sharing Protocol, IEEE/ACM ToN 8(3): 281-293](https://doi.org/10.1109/90.851975)
- [Fan, B., Andersen, D. G., Kaminsky, M., & Mitzenmacher, M. D. (2014) — Cuckoo Filter: Practically Better Than Bloom, ACM CoNEXT 2014](https://doi.org/10.1145/2674005.2674994)
- [Broder, A. & Mitzenmacher, M. (2004) — Network Applications of Bloom Filters: A Survey, Internet Mathematics 1(4): 485-509](https://doi.org/10.1080/15427951.2004.10129096)
