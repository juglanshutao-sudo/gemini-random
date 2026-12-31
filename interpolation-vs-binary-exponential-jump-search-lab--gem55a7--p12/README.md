# 插值查找 vs 二分查找、指数查找与跳跃查找有序数组探索实验

- **项目 ID**：`interpolation-vs-binary-exponential-jump-search-lab--gem55a7--p12`
- **批次号**：`20261231-gem-55a7`（槽位 `P12`）
- **分类**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **状态**：已完成（V3，独立评审 3 份）

## 项目摘要

在 N=16,384 有序数组 × 500 查询 × 12 种子上对比插值、二分、指数与跳跃查找。官方结论：有条件成立（均匀分布中插值仅 3.72 次探测显著优于二分 13.01 次 [t=-141.76, sig=True]；指数偏斜分布 exp(U(0,14)) 中插值退化至 1,121.45 次 [t=+85.45, sig=True]，严重劣于二分 13.01 次；前 2% 局部性查询中指数查找 15.00 次未能击败二分 13.01 次 [H3 已否证]，因 2% 对应前 327 项仍需约 10 轮倍增 + 5 轮二分）。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`
- **复现命令**：`python3 experiment.py`（生成 `results.json` 与 `benchmark_plot.png`）

## V0–V3 迭代记录

- **V0**：完成历史 864 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 3 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 A/B/C 意见：将 H2 文档分布描述与代码统一为 exp(U(0,14))、修正 jump_search 避免重复计数块尾 arr[end]、确保 gen_skewed_arr 严格生成 N=16,384 个唯一键并在文档显式记录 H3 否证结论，复跑实验并视觉复核更新后的图表零重叠。

## 权威参照（≥ 3 项）

- [Perl, Y., Itai, A. & Avni, H. (1978) — Interpolation Search—A Log Log N Search, Communications of the ACM 21(7)](https://doi.org/10.1145/359545.359557)
- [Bentley, J. L. & Yao, A. C. (1976) — An Almost Optimal Algorithm for Unbounded Searching, Information Processing Letters 5(3)](https://doi.org/10.1016/0020-0190(76)90071-5)
- [Shneiderman, B. (1978) — Jump Searching: A Fast Sequential Search Technique, Communications of the ACM 21(10)](https://doi.org/10.1145/359619.359623)
