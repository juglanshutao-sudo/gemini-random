# 通用整数变长编码：Exp-Golomb (k=0/2) vs Elias Delta 与 LEB128 Varint 12 种子探索实验

- **项目 ID**：`exp-golomb-vs-elias-gamma-delta-varint-lab--gem59e2--p11`
- **所属批次**：`20261231-gem-59e2`（P11）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

在 12 种子（每分布 N=4,000）3 类正整数分布上实证评估 Exp-Golomb k=2（EG2）是否严格优于 EG0 (Elias Gamma)、Elias Delta 与 LEB128 Varint。实测 EG2 严格胜场 0/3：小值几何分布下 EG0_Gamma 最优（2.2718 vs EG2 3.1248 bits/int）；中值偏移分布下 LEB128_Varint 最优（8.0 vs EG2 8.9527）；重尾 Zipf 分布下 EG0_Gamma 最优（2.6687 vs EG2 3.326）。官方结论：已否证。

## 探索研发结论

- **官方结论标签**：`已否证`
- **独立评审人数**：3 名（A/B/C 全部独立复现与图表验收）
- **基准对比图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）评定 PASS / PASS_WITH_FIXES：逐比特复现 12 种子均值与配对 t 检验，认可“已否证”诚实结论，图表视觉清晰；评审员 A 建议在解码器中增加截断比特流边界校验。
- **V3**：在 `decode_exp_golomb` 与 `decode_elias_delta` 中增加截断比特流长度检查并抛出 `ValueError`，重跑 12 种子实验并复验 `results.json` 与 `benchmark_plot.png` 数值完全一致。

## 权威参照（≥ 3 项）

- [Teuhola, J. (1978) — A Compression Method for Clustered Bit-Vectors, Information Processing Letters 7(6)](https://www.sciencedirect.com/science/article/abs/pii/0020019078900248)
- [Elias, P. (1975) — Universal Codeword Sets and Representations of the Integers, IEEE Trans. Info. Theory 21(2)](https://ieeexplore.ieee.org/document/1055349)
- [ITU-T H.264 / AVC Recommendation — Exp-Golomb Entropy Coding (Section 9.1)](https://www.itu.int/rec/T-REC-H.264)
