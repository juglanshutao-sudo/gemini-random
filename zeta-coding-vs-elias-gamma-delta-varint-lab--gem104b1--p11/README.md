# Boldi-Vigna Zeta 编码 (k=3) vs Elias Gamma/Delta/LEB128 通用整数压缩 12 种子探索实验

- **项目 ID**：`zeta-coding-vs-elias-gamma-delta-varint-lab--gem104b1--p11`
- **批次 / 槽位**：`20270102-gem-104b1` / `P11`
- **分类**：D · 探索研发与对照实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：3
- **官方结论标签**：`有条件成立`
- **基准可视化**：![benchmark_plot](benchmark_plot.png)


## 项目简介

12 种子可复现无损往返编解码探索实验：在幂律 Zipf(s=1.25) 分布上 Zeta(k=3) 均值 6.69 bpi 显著优于 Elias-Gamma (7.31)、Elias-Delta (6.94) 与 LEB128-Varint (9.35)，且在 Uniform(1..1024) 也保持最低 (13.17 bpi)；但在陡峭小整数几何分布 Geo(p=0.35) 上 Zeta(k=3) (3.80 bpi) 显著劣于 Elias-Gamma (2.95) 与 Elias-Delta (3.37)。官方结论：有条件成立。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：3 名独立评审（A/B/C）全部给出 PASS：无损往返断言完备、配对 t 检验准确、诚实记录 Geo(p=0.35) 劣势并给出「有条件成立」，图表清晰无遮挡。
- **V3 修复与复验**：3 名独立评审全票通过，保持代码、数据与图表完全一致。

## 权威参照（≥3）

- [Boldi, P. & Vigna, S. (2005) — Codes for the World Wide Web (Internet Mathematics)](https://doi.org/10.1080/15427951.2005.10129113)
- [Elias, P. (1975) — Universal Codeword Sets and Representations of the Integers (IEEE TIT)](https://doi.org/10.1109/TIT.1975.1055349)
- [WebGraph Framework — Zeta & Universal Integer Codes Reference](https://webgraph.di.unimi.it/)
