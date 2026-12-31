# rANS 非对称数字系统 vs Huffman 与香农熵下界无损压缩探索实验

- **批次 / 槽位**：`20261231-gem-72u6` / `P13`
- **分类**：D · 探索性算法与系统科学基准实验
- **状态**：已完成（`V3`）
- **独立评审数**：3 名
- **官方结论标签**：`有条件成立`
- **入口文件**：`experiment.py`

## 项目简介

12 种子（20267241–20267252, L=4096, 100% 无损往返校验）熵编码实验：高偏斜二元信源（p=0.92）下 rANS 仅需 0.4144 bps（距香农熵 0.4076 仅 +0.0068），远优于受整数码长下限束缚的 Huffman（1.0000 bps, t=-150.249）；Zipf-16 下 rANS 2.8468 vs Huffman 2.8733；均匀 16 元信源下 rANS 4.0039 vs Huffman 4.0000（工程等价 <0.03 bps）。官方结论：有条件成立。

## 实测验证结果

python3 experiment.py 12 种子 100% 无损往返通过，verdict=有条件成立，视觉核查 benchmark_plot.png 清晰无重叠。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## 独立评审与 V3 修复记录

- **V2 独立评审**：3 名独立评审员（C=通过，A/B=建议修复后通过）：指出 huffman_encode_decode_bits 存在死代码 heap 循环、图表小数位仅 2 位无法分辨 4.004 vs 4.000、图例带下划线且应在结果中诚实披露不含频次表头及 32-bit 末态冲刷开销。
- **V3 修复与复验**：删除死代码循环、图注改为 3 位小数并抬升至误差棒上方、图例改为 Shannon H、动态绑定 verdict_en 并在 results.json 写入完整口径说明，重跑 12 种子并视觉验收图表无重叠。

## 参考资料

- [Duda, J. (2013) — Asymmetric Numeral Systems: Entropy Coding Combining Speed of Huffman Coding with Compression Rate of Arithmetic Coding](https://arxiv.org/abs/1311.2540)
- [Huffman, D. A. (1952) — A Method for the Construction of Minimum-Redundancy Codes, Proc. IRE](https://ieeexplore.ieee.org/document/4051119)
- [Shannon, C. E. (1948) — A Mathematical Theory of Communication, Bell System Technical Journal](https://ieeexplore.ieee.org/document/6773024)
