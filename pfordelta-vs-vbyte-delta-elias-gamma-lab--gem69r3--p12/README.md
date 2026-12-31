# P12 · PForDelta 对比 FoR / VByte / Elias-Gamma 倒排索引整数压缩边界探索实验

- **项目 ID**：`pfordelta-vs-vbyte-delta-elias-gamma-lab--gem69r3--p12`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：D · 探索性算法基准、可证伪假设与统计实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **官方实验结论**：`有条件成立`

## 简介

探索研发项目（12 种子，n=4,096，df=11 配对 t 检验）：系统评估 PForDelta 在三种倒排文档间隔分布下的比特/整数（BPI）压缩率。在 2% 大离群值分布下 PForDelta 仅需 4.64 BPI，显著优于 FoR (17.09)、VByte (8.34) 与 Elias-Gamma (6.65)；在均匀小间隔下略逊于 FoR 0.0625 BPI（块头开销）；在 15% 突发聚簇大间隔下被 Elias-Gamma (6.35) 与 VByte (9.20) 反超（10.61 BPI），官方结论：有条件成立。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）交叉审计：确认四种编解码器全部具备无损往返断言验证，12 种子配对 t 检验与三种分布的失效边界划分严谨，结论「有条件成立」与实测数据完全一致。
- **V3**：保留经 3 名评审核验通过的 12 种子实验数据与三联对比图，视觉复验图表无重叠并补齐规范文档与账本。

## 参考资料

- [Zukowski, M. et al. (2006) — Super-Scalar RAM-CPU Cache Compression (PForDelta), ICDE 2006](https://doi.org/10.1109/ICDE.2006.150)
- [Lemire, D. & Boytsov, L. (2015) — Decoding Billions of Integers per Second Through Vectorization, SPE 45(1)](https://doi.org/10.1002/spe.2203)
- [Elias, P. (1975) — Universal Codeword Sets and Representations of the Integers, IEEE Trans. Info. Theory 21(2)](https://doi.org/10.1109/TIT.1975.1055349)
