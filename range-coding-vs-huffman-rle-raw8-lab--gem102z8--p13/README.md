# 熵编码压缩对比（32-bit Range Coding vs Static Huffman vs Byte RLE vs Raw-8）12 种子对照实验

- **批次编号**：`20270102-gem-102z8`（`P13` / `gem102z8`）
- **项目目录**：`range-coding-vs-huffman-rle-raw8-lab--gem102z8--p13`
- **分类**：`D` — 探索研发与对照实验
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **当前阶段**：`V3`（已完成）
- **官方结论标签**：`有条件成立`

## 项目简介

12 种子（8,000 符号，偏态二元 p=0.92 / Zipf-16 s=1.4 / 均匀二进位 Uniform-16）探索实验：计入显式头开销（Range Coding 频率表 α×16 bit；Static Huffman 码长表）后，Range Coding 在偏态二元（total_bps 0.4098 vs 1.0002，t=−160.97）与 Zipf-16（2.8776 vs 2.8881，t=−10.74）显著优于 Huffman；但在 Uniform-16 均匀二进位分布上因频率表头开销反落后 +0.0231 bps（4.0311 vs 4.0080，t=+155.29），且纯 Python 编解码耗时长 8–11×。官方结论：有条件成立。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 3 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：根据 Reviewer-B 与 Reviewer-C 的关键 NEEDS_FIX 评审意见：补充同时核算 payload_bps 与含显式头开销的 total_bps，将名称修正为 Static Huffman，以 total_bps 作为主假设判定门控使 Uniform-16 暴露 +0.0231 bps 劣势，从而将结论由原“成立”诚实修订为“有条件成立”，并在 benchmark_plot.png 补齐 Raw-8 (8.0 bps) 参考虚线及 JSON 安全 null 处理。

## 运行与复验方式

```bash
python3 experiment.py
```

## 权威参照（References）

- [Martin, G. N. N. (1979): Range Encoding — An Algorithm for Removing Redundancy from a Digitised Message](https://sachingarg.com/compression/entropy_coding/range_coder.pdf)
- [Huffman, D. A. (1952): A Method for the Construction of Minimum-Redundancy Codes (Proc. IRE)](https://doi.org/10.1109/JRPROC.1952.273898)
- [Shannon, C. E. (1948): A Mathematical Theory of Communication (Bell System Technical Journal)](https://doi.org/10.1002/j.1538-7305.1948.tb01338.x)
