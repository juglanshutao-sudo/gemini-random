# 探索实验室：前向纠错码对比（Uncoded vs Rep3 vs Hamming(7,4) vs GF(16) RS(15,9)）

- **项目 ID**：`error-correct-hamming-crc-reed-solomon-lab--gem27b4--p11`
- **所属批次**：`20261230-gem-27b4`（槽位 `P11`）
- **类别**：`E` — 探索性多基线多种子对比实验研发
- **当前阶段**：`V3`（已完成，独立评审数：3）
- **入口文件**：`experiment.py`

## 简介

纯 Python 实现 GF(2⁴) 上 RS(15,9)（Berlekamp-Massey/Euclid 译码，t=3 符号纠错）与 Hamming(7,4)、3 次重复码，跨 12 随机种子在 BSC(p=0.02)、8-bit 突发错误与高噪 BSC(p=0.08) 下对比帧错误率（FER）：RS(15,9) 在 BSC(0.02) 降 FER 95.07%（H1 成立）、在 8-bit 突发下 FER=0.000 完胜 Hamming 1.000（H2 成立），但在高噪 BSC(0.08) 下 FER=0.644 劣于码率更低的 Rep(3) 0.481（H3 证伪），诚实结论「部分成立」。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **实验数据与图表**：见同目录 `results.json` 与 `benchmark_plot.png`（已执行视觉核查，12 随机种子 `2701..2712` 可完全复现）。

## 复现与验证

```bash
python3 experiment.py --self-test && python3 experiment.py
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 3 名独立只读子智能体代码与方法学审计。
- **V3**：3 名独立评审一致 PASS：GF(16) 有限域算术、RS(15,9) 编解码与 Hamming(7,4) 校验矩阵均精确，12 种子可完全复现，H1=True/H2=True/H3=False 对应「部分成立」结论严谨。

## 权威参照（≥ 3 项）

- [Reed, I. S. & Solomon, G. (1960). Polynomial Codes Over Certain Finite Fields. J. SIAM](https://doi.org/10.1137/0108018)
- [Hamming, R. W. (1950). Error Detecting and Error Correcting Codes. Bell System Technical Journal](https://doi.org/10.1002/j.1538-7305.1950.tb00463.x)
- [Reed-Solomon error correction — Wikipedia](https://en.wikipedia.org/wiki/Reed%E2%80%93Solomon_error_correction)
