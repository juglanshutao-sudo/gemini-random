# P13 · Robin Hood 哈希 vs 线性探测 / 双重哈希 / 拉链法最大探查距探索实验

- **项目 ID**：`linear-probing-vs-robin-hood-double-hash-lab--gem71t5--p13`
- **所属批次**：`20261231-gem-71t5`（阶段 `V3 已完成`）
- **类别**：D · 探索性算法基准、可证伪假设与统计实验
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方结论**：`成立`

## 项目简介

探索研发项目（M=4099，12 种子，df=11 配对 t 检验）：检验 Robin Hood 哈希在 α=0.50/0.85/0.92 下能否显著压缩最大探查距（max PSL）与未命中早停探查成本。实测 α=0.92 时 Robin Hood max PSL 仅 26.83，较线性探测（285.67, t=-8.25）降低 90.6%、较双重哈希（52.92, t=-5.68）降低 49.3%，未命中探查从 67.91 降至 6.85（t=-11.77），且命中均值与线性探测基本持平（6.32 vs 6.28）。官方结论：成立。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,120 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能、自测脚本或多基线实验实现与首轮验证。
- **V2**：3 名独立评审员（A/B/C）一致评 PASS：12 种子 100% 比特级可复现，早停逻辑、方差压缩机制与 3 负载因子配对 t 检验完全准确，图表清晰无遮挡。
- **V3**：保留经 3 名评审员全票通过的实验脚本与图表，补齐完整元数据与报告并复验通过。

## 权威参照

- [Celis, P., Larson, P.-Å., & Munro, J. I. (1985) — Robin Hood Hashing, Proc. 26th IEEE FOCS, 281–288](https://doi.org/10.1109/SFCS.1985.48)
- [Viola, A. (2005) — Exact Distribution of Individual Displacements in Linear Probing Hashing, ACM TALG 1(2), 214–242](https://doi.org/10.1145/1103963.1103965)
- [Cormen, T. H. et al. (2022) — Introduction to Algorithms (4th ed.), Ch. 11.4 Open Addressing, MIT Press](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
