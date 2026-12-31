# Shannon-Fano vs Huffman 与定长编码冗余度 12 种子探索实验

- **项目编号**：`shannon-fano-vs-huffman-fixed-entropy-lab--gem61g4--p13`（批次 `20261231-gem-61g4` · 槽位 `P13`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **当前阶段**：V3（已完成）
- **官方实验结论**：`有条件成立`（12 种子 `SEEDS=6101..6112`，`df=11, t_crit=2.201`，3 名独立评审交叉核验）
- **实测数据与图表**：`results.json`、`benchmark_plot.png`

## 项目概述

在 12 种子 × 3 概率分布（near_uniform_16、zipf_32、skewed_adversarial_16）上检验 Shannon-Fano 相对 Huffman 的平均码长冗余是否 ≤1% 且全部显著优于定长编码。实测 3 场景均值冗余均 ≤1%（+0.949% / +0.311% / +0.218%），但在 near_uniform_16 中 Shannon-Fano（4.0380）反而显著劣于定长编码 4.0000（t=+69.09），仅在 zipf_32（t=-44.14）与 skewed_adversarial_16（t=-53.93）上显著胜出。官方结论：有条件成立。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：3 名独立评审员（A/B/C）完成交叉核验：评审员 B/C 均评 PASS（评审员 C 逐比特复现熵值、Huffman/SF/定长码长与配对 t 检验至 0.000e+00，确认“有条件成立”结论诚实严谨、图表清晰）；评审员 A 评 PASS_WITH_FIXES，建议为单符号退化分布 `len(probs)==1` 返回 `{0: 1}`。
- **V3**：在 `shannon_fano_lengths` 中新增单符号 `{0: 1}` 边界防护，重跑 12 种子实验确认全部数值与“有条件成立”结论逐比特一致。

## 权威参考资料

- [Shannon, C. E. (1948) — A Mathematical Theory of Communication, Bell System Technical Journal 27:379–423](https://ieeexplore.ieee.org/document/6773024)
- [Huffman, D. A. (1952) — A Method for the Construction of Minimum-Redundancy Codes, Proc. IRE 40(9):1098–1101](https://ieeexplore.ieee.org/document/4051119)
- [Cover, T. M. & Thomas, J. A. (2006) — Elements of Information Theory (2nd ed.), Chapter 5](https://onlinelibrary.wiley.com/doi/book/10.1002/047174882X)
