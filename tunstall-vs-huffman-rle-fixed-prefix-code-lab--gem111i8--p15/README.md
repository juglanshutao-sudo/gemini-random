# Tunstall (8-bit VF) 变长到定长编码 vs Huffman / RLE / 定长码 12 种子探索实验

- **项目 ID**: `tunstall-vs-huffman-rle-fixed-prefix-code-lab--gem111i8--p15`
- **所属批次**: `20270102-gem-111i8`（槽位 `P15`，类别 `D · 探索研发与对照实验`）
- **入口文件**: `experiment.py`
- **当前状态**: `已完成（V3）`｜**独立评审**: `3 名`
- **官方实验结论**: **成立**

## 项目简介

12 种子无损往返编解码对照实验（df=11, t_crit=2.201）：在极偏二元信源 p=0.95（H=0.2864）上，8-bit Tunstall 编码均值 0.3273±0.0077 bps 突破单符号 Huffman 1.000 bps 理论下界（t=-302.08）且显著优于 RLE（0.8645, t=-66.46）；在中等偏斜二元信源 p=0.70（H=0.8813）达 0.8922 bps（vs Huffman 1.000, t=-78.37; RLE 3.7621, t=-265.36）；在 4 符号偏斜信源（H=1.319）达 1.3932 bps 优于 Huffman（1.4483, t=-19.77）、RLE（4.7459）与定长码（2.000）。官方结论：成立。

## 复现与基准可视化

运行 `python3 experiment.py` 可在 12 个固定随机种子上完整复现 `results.json` 与 `benchmark_plot.png`。

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 3 名独立评审（A/C PASS，B MAJOR_FIX）：A/C 确认无损编解码与 12 种子统计精确无误；B 指出 3 处边界缺陷——字母表大小 k<2 导致字典扩展死循环、字典树叶哨兵复用整数 -1 与负符号冲突、以及空输入流缺少守卫。
- **V3**: 添加 k<2 与空流 ValueError 守卫，以唯一对象哨兵 _LEAF = object() 替代 -1，通过负符号 [-1, 0, -1, -1, 0] 往返测试并重跑 12 种子（结论维持「成立」）。

## 权威参照（≥ 3 条）

- [Tunstall, B. P. (1967) — Synthesis of Noiseless Compression Codes (PhD Thesis, Georgia Institute of Technology)](https://smartech.gatech.edu/handle/1853/30679)
- [Huffman, D. A. (1952) — A Method for the Construction of Minimum-Redundancy Codes (Proc. IRE, 40(9), 1098–1101)](https://doi.org/10.1109/JRPROC.1952.273898)
- [Savari, S. A. & Gallager, R. G. (1997) — Generalized Tunstall Codes for Sources with Memory (IEEE TIT)](https://doi.org/10.1109/18.556121)
