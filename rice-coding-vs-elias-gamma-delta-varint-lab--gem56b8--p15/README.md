# Golomb-Rice 编码 (k=3) vs Elias Gamma、Elias Delta 与 LEB128 Varint 探索实验

- **项目 ID**：`rice-coding-vs-elias-gamma-delta-varint-lab--gem56b8--p15`
- **批次号**：`20261231-gem-56b8`（槽位 `P15`）
- **分类**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **状态**：已完成（V3，独立评审 3 份）

## 项目摘要

在 3 类 5,000 正整数分布 × 12 种子上对比定参 Rice(k=3, M=8)、Elias Gamma、Elias Delta 与 LEB128 Varint（100% 无损往返校验）。官方结论：有条件成立（匹配几何分布 p=0.125 上 Rice 4.525 bpi 精准贴合理论值 4.523 且显著优于 Gamma 5.191 [t=-80.49]、Delta 5.638 与 Varint 8.000；小几何 p=0.50 上 Rice 因固定 k+1=4 位下限劣于 Gamma 2.275 [t=+287.65]；重尾 Zipf α=1.6 [cap=4096] 上 Rice 因一元商数膨胀飙升至 10.111 bpi，显著劣于 Gamma 4.076、Delta 4.189 与 Varint 8.329）。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`
- **复现命令**：`python3 experiment.py`（生成 `results.json` 与 `benchmark_plot.png`）

## V0–V3 迭代记录

- **V0**：完成历史 880 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 3 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 A/B/C 意见：为 encode_rice/gamma/delta 增加 x>=1 定义域校验、将 rice_vs_delta 纳入 h3_zipf_explodes 布尔判定以与假设文档严格一致、在图表 Regime 3 标题显式标注 cap=4096 截断上限，复跑实验并视觉复核更新后的图表零重叠。

## 权威参照（≥ 3 项）

- [Golomb, S. W. (1966) — Run-Length Encodings, IEEE Trans. Information Theory 12(3)](https://doi.org/10.1109/TIT.1966.1053907)
- [Rice, R. F. (1979) — Some Practical Universal Noiseless Coding Techniques, JPL Publication 79-22](https://ntrs.nasa.gov/citations/19790014634)
- [Elias, P. (1975) — Universal Codeword Sets and Representations of the Integers, IEEE Trans. Information Theory 21(2)](https://doi.org/10.1109/TIT.1975.1055349)
