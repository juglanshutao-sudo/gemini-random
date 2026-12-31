# Misra-Gries 重击者草图 vs Count-Min Sketch、Space-Saving 与精确计数探索实验

- **项目 ID**：`misra-gries-vs-cms-spacesaving-heavyhitter-lab--gem55a7--p11`
- **批次号**：`20261231-gem-55a7`（槽位 `P11`）
- **分类**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **状态**：已完成（V3，独立评审 3 份）

## 项目摘要

在 3 类 15,000 样本流式工况 × 12 种子上，对比等空间预算下的 Misra-Gries (k=32)、Space-Saving (k=32)、Count-Min Sketch (4×16) 与精确计数。官方结论：有条件成立（Zipf α=1.2 重尾流中 MG L1 误差 33.3% 显著优于 CMS 42.7% [t=-33.95, sig=True]，但 Space-Saving 仅 4.0% 更优；在 Burst-Then-Noise 对抗流中 MG 全局减量致误差飙升至 65.2% 而 Space-Saving 保持 0.0% [t=+999.0, deterministic]；在平缓 Zipf α=0.6 流中三者均严重失真且 MG 99.8% 反低于 SS 131.7%，H2 未成立）。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`
- **复现命令**：`python3 experiment.py`（生成 `results.json` 与 `benchmark_plot.png`）

## V0–V3 迭代记录

- **V0**：完成历史 864 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 3 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 A/B/C 意见：为 paired_t_df11 增加 var_d > 1e-18 护栏并标注 deterministic 标志（消除零方差 IEEE-754 伪巨值 1.95e16）、移除未使用 hashlib 导入、修正 H3 文档说明（CMS 在对抗流亦因哈希碰撞达 90.2% 误差，仅 Space-Saving 保持 0.0%），复跑 12 种子实验完全复现。

## 权威参照（≥ 3 项）

- [Misra, J. & Gries, D. (1982) — Finding Repeated Elements, Science of Computer Programming 2(2)](https://doi.org/10.1016/0167-6423(82)90012-0)
- [Metwally, A., Agrawal, D. & El Abbadi, A. (2005) — Efficient Computation of Frequent and Top-k Elements in Data Streams (Space-Saving), ICDT](https://doi.org/10.1007/978-3-540-30570-5_27)
- [Cormode, G. & Muthukrishnan, S. (2005) — An Improved Data Stream Summary: The Count-Min Sketch and its Applications, J. Algorithms 55(1)](https://doi.org/10.1016/j.jalgor.2003.12.001)
