# Bounded-Load Consistent Hashing (c=1.25) vs Ring, HRW & Jump Hash 12 种子对照实验

- **项目 ID**：`bounded-load-consistent-hash-vs-ring-hrw-jump-lab--gem99w5--p15`
- **批次 / 槽位**：`20270102-gem-99w5` / `P15`
- **类别**：D（探索研发与对照实验）
- **入口文件**：`experiment.py`
- **配额属性**：探索研发=是 · 真实需求证据=否 · 独立评审=3 人次
- **官方结论**：`有条件成立`
- **当前状态**：`已完成 (V3)`

## 简介

12 种子（9901–9912，20 节点 4000 请求）一致性哈希对照实验：Zipf(α=1.2) 热点偏斜下 Bounded-Load 将峰值/均值负载严格封顶于 1.250x（vs Ring 6.016x / HRW 6.145x / Jump 5.873x，均 p<0.05）；10% 缩容重映射率 10.16%（vs Ring 10.01% p<0.05，HRW 10.06% n.s.，Jump 9.91%）。官方结论：有条件成立。

## V3 评审修复与验证记录

应用三名独立评审（Reviewer-A/B/C）修复：新增空 `nodes` 列表 `ValueError` 防护，并在 `key_finding` 中严格区分 HRW（10.06%, n.s., t=0.3934）、ClassicRing（10.01%, p<0.05）与 JumpHash（9.91%）；12 种子复验并视觉验收图表。

## 基准图表

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [Mirrokni, Thorup & Zadimoghaddam (2018): Consistent Hashing with Bounded Loads (SODA 2018 / arXiv:1608.01350)](https://arxiv.org/abs/1608.01350)
- [Lamping & Veach (2014): A Fast, Minimal Memory, Consistent Hash Algorithm (Jump Consistent Hash, arXiv:1406.2294)](https://arxiv.org/abs/1406.2294)
- [Thaler & Ravishankar (1998): Using Name-Based Mappings to Increase Hit Rates (HRW / Rendezvous Hashing, IEEE/ACM ToN)](https://doi.org/10.1109/90.663936)
