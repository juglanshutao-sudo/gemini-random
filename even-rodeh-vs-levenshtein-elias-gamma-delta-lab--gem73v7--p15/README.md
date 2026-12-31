# Even-Rodeh 通用整数编码 vs Levenshtein / Elias Gamma / Delta 码长探索实验

- **项目 ID**：`even-rodeh-vs-levenshtein-elias-gamma-delta-lab--gem73v7--p15`
- **批次 / 槽位**：`20261231-gem-73v7` / `P15`
- **分类**：D · 探索性算法与系统科学基准实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名
- **官方实验结论**：`已否证`

## 项目简介与实测结果

12 种子（7361–7372, 100% 编解码无损往返校验）通用前缀整数编码探索实验：实测 Even-Rodeh 在全部 3 种分布下平均码长均显著劣于 Elias Delta（geometric_small: 3.334 vs 3.115, t=+32.905；zipf_medium: 12.468 vs 11.521, t=+323.709；heavy_tail_huge: 31.438 vs 30.340, t=+921.397），0/3 工况胜出。原假设被严格否证，官方结论：已否证。

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C 全部 PASS）：核验 Even-Rodeh / Levenshtein / Elias Gamma / Elias Delta 编解码无损性、12 种子配对 t 检验与“已否证”结论严谨诚实；评审员补充指出 zipf_medium 实际采样为连续对数均匀分布，且 Even-Rodeh 的理论优势仅在极大整数渐近极限（远超 10^9）或需字典序保序时体现。
- **V3**：在 README 与元数据中如实记录分布采样细节及 Even-Rodeh 渐近交叉点说明，保留诚实的“已否证”结论并归档。

## 权威参照（≥ 3 项）

- [Even, S. & Rodeh, M. (1978) — Economical Encoding of Commas Between Strings, CACM 21(4)](https://dl.acm.org/doi/10.1145/359460.359480)
- [Elias, P. (1975) — Universal Codeword Sets and Representations of the Integers, IEEE Trans. Inf. Theory](https://ieeexplore.ieee.org/document/1055349)
- [Levenshtein, V. I. (1968) — On the Redundancy and Delay of Decodable Coding of Natural Numbers, Systems Theory Research](https://en.wikipedia.org/wiki/Levenshtein_coding)
