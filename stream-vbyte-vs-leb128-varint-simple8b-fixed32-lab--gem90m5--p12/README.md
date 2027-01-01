# StreamVByte vs LEB128 / Simple-8b / Fixed32 整数压缩与解码权衡实验室

- **项目编号**：`stream-vbyte-vs-leb128-varint-simple8b-fixed32-lab--gem90m5--p12`（批次 `20270101-gem-90m5` · 槽位 `P12`）
- **分类**：D · 探索性算法与系统基准实验
- **配额标签**：探索研发（官方结论：**有条件成立**）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审 3 次）

## 简介

12 种子无损往返验证（12,000 整数×3 分布）：SmallGeom 上 Simple-8b 以 5.03 bpi 领先 StreamVByte 10.00 bpi；MixedBimodal 上 StreamVByte 压缩率 12.69 bpi（t=-141.14）与纯 Python 解码 2.59 ms（t=-12.73）双双显著优于 LEB128（14.13 bpi / 2.79 ms）；Large28bit 上 StreamVByte 因控制字开销膨胀至 33.53 bpi > Fixed32 32.00 bpi，官方结论：有条件成立。

## 实证结果与图表

- 官方结论：**有条件成立**（12 种子配对 $t$ 检验，df=11，$|t_{crit}|=2.201$）
- 原始数据：`results.json`
- 可视化图表：`benchmark_plot.png`

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 3 份独立评审核查。
- **V3**：根据 3 名独立评审补齐 Anh & Moffat 标准 16 选择器 Simple-8b 表（含 240/120 零游程选择器 0/1）与 v>=2^60 溢出守卫、修复 dec_leb128 长度截断边界，并采用预热+3 次中位数计时消除 Fixed32 GC 抖动。

## 权威参照

- [D. Lemire, N. Kurz & C. Rupp, Stream VByte: Faster Byte-Oriented Integer Compression (IPL 2018)](https://arxiv.org/abs/1709.08990)
- [V. N. Anh & A. Moffat, Index Compression Using 64-Bit Words (Simple-8b, SPE 2010)](https://onlinelibrary.wiley.com/doi/10.1002/spe.948)
- [Google Protocol Buffers — Base 128 Varints Encoding](https://protobuf.dev/programming-guides/encoding/#varints)
