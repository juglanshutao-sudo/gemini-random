# Exploratory Lab: Lossless Entropy Coding Redundancy (Static Huffman vs Streaming rANS vs Shannon Bound)

- **项目编号**：`huffman-vs-ans-entropy-lab--gem15b4--p13`（批次 `20261230-gem-15b4` / 槽位 `P13`）
- **分类**：E · 探索研发与对照实验
- **状态**：已完成（V3，独立评审数：3）
- **入口文件**：`entropy_coding_lab.py`

## 简介
12-seed lossless entropy coding benchmark (N=20,000, verified 100% lossless round-trip on every seed) comparing Static Huffman, 12-bit quantized Streaming rANS, Shannon entropy H, and Fixed-Width. On skewed 4-symbol (p0=0.85), rANS achieves 0.0014 bps redundancy (<=0.03) and cuts size by 34.76% vs Huffman (>=20%). On 16-symbol Zipf, both stay within 0.08 bps of H and rANS cuts Huffman's redundancy gap by 97.30% (>=60%). Unanimous 3/3 verdict: 成立.

## 探索研发结论
- **官方结论标签**：`成立`（3 名独立评审全票一致）
- **结果文件**：`results.json`、`benchmark_plot.png`（已视觉检查）

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 3 名独立只读子智能体评审。
- **V3**：Added per-seed std_bps reporting and explicit static model table-header overhead accounting (K×4/N bps canonical Huffman vs K×12/N bps 12-bit rANS) in results.json; 3/3 unanimous verdict: 成立.

## 权威参考
- [Duda, J. (2014) Asymmetric Numeral Systems: Entropy Coding Combining Speed of Huffman Coding with Compression Rate of Arithmetic Coding](https://arxiv.org/abs/1311.2540)
- [Huffman, D. A. (1952) A Method for the Construction of Minimum-Redundancy Codes — Proc. IRE](https://doi.org/10.1109/JRPROC.1952.273898)
- [Shannon, C. E. (1948) A Mathematical Theory of Communication — Bell System Technical Journal](https://doi.org/10.1002/j.1538-7305.1948.tb01338.x)
