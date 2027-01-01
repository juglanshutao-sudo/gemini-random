# BWT+MTF+RLE vs MTF+RLE / Raw RLE / LZ77-W255 跨语料无损压缩比对比实验

- **项目编号**：`mtf-rle-vs-raw-rle-bwt-mtf-zlib-entropy-lab--gem91n6--p15`（批次 `20270101-gem-91n6` · 槽位 `P15`）
- **分类**：`D` — 探索性算法与系统基准实验
- **迭代状态**：`V3` 已完成（独立评审数：`3`）
- **官方实验结论**：`有条件成立`（12 种子配对 t 检验，`df=11, t_crit=2.201`）

## 简介与核心结果

12 种子配对 t 检验（df=11, 4 KB 语料块）：BWT+MTF+RLE 在结构化日志 (0.3089) 与英文短语 (0.2450) 上均显著优于纯 Python LZ77-W255 (0.4218 / 0.3399)、MTF+RLE 与 Raw RLE；但在高熵随机字节上因 4B 主索引头轻微膨胀至 1.0098（反劣于 Raw RLE 1.0078），官方结论：有条件成立。

## 快速运行

- 入口文件：`experiment.py`
- 运行方式：`python3 experiment.py`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 3 名独立只读子智能体执行代码与实验审查。
- **V3**：根据 3 名独立评审为 bwt_encode 增加空字节串守卫、为 lz77_dec 增加 dist==0/越界回指守卫、修复 paired_t 零方差负均值分支，并在 README 中明确说明滑动窗口对比基线为纯 Python LZ77-W255（而非 C 扩展 zlib）。

## 权威参照（References）

- [M. Burrows & D. J. Wheeler, A Block-Sorting Lossless Data Compression Algorithm (DEC SRC TR-124, 1994)](https://www.hpl.hp.com/techreports/Compaq-DEC/SRC-RR-124.pdf)
- [J. L. Bentley et al., A Locally Adaptive Data Compression Scheme (Move-To-Front, CACM 1986)](https://dl.acm.org/doi/10.1145/5684.5688)
- [J. Ziv & A. Lempel, A Universal Algorithm for Sequential Data Compression (IEEE Trans. IT, 1977)](https://ieeexplore.ieee.org/document/1055714)
