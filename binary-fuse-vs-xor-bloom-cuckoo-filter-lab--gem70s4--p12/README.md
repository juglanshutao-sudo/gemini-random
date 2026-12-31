# P12 · Binary Fuse Filter vs Xor8 / Bloom / Cuckoo8 空间-误报率前沿探索实验

- **项目 ID**：`binary-fuse-vs-xor-bloom-cuckoo-filter-lab--gem70s4--p12`
- **所属批次**：`20261231-gem-70s4`（阶段 `V3` · 状态 `已完成`）
- **分类**：D · 探索性算法基准、可证伪假设与统计实验
- **入口文件**：`run_experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方结论**：`部分成立`

## 项目概述

探索研发项目（N=16,000 键，10,000 负查询，12 种子，df=11）：检验 8-bit Binary Fuse 滤波器是否同时在每键比特数（BPK）与误报率（FPR）上优于 Xor8、Bloom 与 4-slot Cuckoo8。实测 BinaryFuse8（10.24 bpk, FPR 0.37%）显著省于 Bloom（11.54 bpk, 0.40%）与 Cuckoo8（16.38 bpk, 1.50%, t=30.15），但因 N=16,000 时小规模段冗余系数较大而略高于 Xor8（9.86 bpk, 0.40%）。官方结论：部分成立。

## 实验结果图表

![实验结果对比图](results_chart.png)

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,104 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员核查：评审员 A/B/C 指出 Xor8/BinaryFuse8 未对重复键去重、确定性 BPK 差值（sd=0）输出哨兵值 ±1e9 不规范、注释中 Cuckoo8 误报倍数与实测 48.8% 负载下 ~4× 不符，以及右图标题偏长。
- **V3**：添加输入去重、在 paired_t 中以 t_stat=None + deterministic=True 规范表示零方差确定性差异、修正 Cuckoo8 注释并精简右图标题；重跑 12 种子并视觉复验图表，诚实保持官方结论「部分成立」。

## 权威参考参照

- [Graf, T. M. & Lemire, D. (2022) — Binary Fuse Filters: Fast and Smaller Than Xor Filters, ACM JEA 27](https://doi.org/10.1145/3510449)
- [Graf, T. M. & Lemire, D. (2020) — Xor Filters: Faster and Smaller Than Bloom and Cuckoo Filters, ACM JEA 25](https://doi.org/10.1145/3376122)
- [Fan, B. et al. (2014) — Cuckoo Filter: Practically Better Than Bloom, ACM CoNEXT 2014](https://doi.org/10.1145/2674005.2674994)
