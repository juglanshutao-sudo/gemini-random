# LZW 字典压缩 vs 静态 Huffman、RLE 与 BWT+MTF+Huffman 探索实验

- **批次 / 槽位**：`20261231-gem-51w3` / `P13`
- **类别**：D · 探索研发与多基线统计基准实验
- **状态**：已完成（V3）
- **独立评审数**：3
- **官方结论标签**：`有条件成立`
- **入口文件**：`experiment.py`

## 简介
在 n=1200 字节三工况 × 12 种子上对比变宽 LZW（9-12 bit）、静态 Huffman、RLE 与 BWT+MTF+Huffman 的压缩比特率（bps），全部四种编解码器均内置精确无损往返断言。官方结论：有条件成立（R1 结构化日志 LZW 3.47 bps 显著优于 Huffman 5.32 与 RLE 15.77，但逊于 BWT+MTF+Huff 1.93；R2 高熵 IID 下 LZW 膨胀至 9.01 bps > Huffman 6.64 bps）。

## V3 独立评审修复与复验
响应评审 [MED] 意见：为 Huffman 与 BWT+MTF+Huff 补齐完整比特流解码与 LF-mapping 逆 BWT 往返断言，并补计 9-bit 符号表计数头信息后重跑全部 12 种子。

## 权威参照
- [Welch (1984) — A Technique for High-Performance Data Compression (LZW), IEEE Computer](https://doi.org/10.1109/MC.1984.1659158)
- [Burrows & Wheeler (1994) — A Block-Sorting Lossless Data Compression Algorithm, DEC SRC Research Report 124](https://www.hpl.hp.com/techreports/Compaq-DEC/SRC-RR-124.html)
- [Cover & Thomas — Elements of Information Theory (2nd ed.)](https://doi.org/10.1002/047174882X)
