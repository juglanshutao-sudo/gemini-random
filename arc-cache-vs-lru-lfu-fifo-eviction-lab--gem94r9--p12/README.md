# ARC 自适应替换缓存 vs LRU / LFU / FIFO 扫描污染与相位漂移 12 种子对照实验

- **项目 ID**：`arc-cache-vs-lru-lfu-fifo-eviction-lab--gem94r9--p12`
- **批次**：`20270101-gem-94r9`（槽位 `P12` / 分类 `D - 探索性算法与系统基准实验`）
- **入口文件**：`experiment.py`
- **独立评审数**：3 名
- **官方结论**：`成立`

## 项目简介

12 种子配对 t 检验（df=11, t_crit=2.201, C=128, 12,000 请求/种子）：扫描污染负载下 ARC 命中率 75.13% 显著击败 LRU（65.13%, +10.00pp, t=264.88）并与 LFU 持平；相位漂移负载下 ARC 命中率 93.18% 显著击败 LFU（61.71%, +31.47pp, t=38.92）且仅微幅落后 LRU -0.22pp（t=-5.25，落在预设 1.5pp 容差内）；官方结论：成立。

## V3 评审修复与复验记录

响应 Reviewer-C 评审修复：在 results.json 完整落盘 12 种子逐条 records，修正冷扫描/相位键集数量注释，并在 verdict_note 中如实写明相位漂移场景 ARC 落后 LRU -0.22pp（t=-5.25）及扫描场景 hot=96<C=128 致使 ARC==LFU。

## 权威参照

- [N. Megiddo & D. S. Modha, ARC: A Self-Tuning, Low Overhead Replacement Cache (USENIX FAST, 2003)](https://www.usenix.org/conference/fast-03/arc-self-tuning-low-overhead-replacement-cache)
- [N. Megiddo & D. S. Modha, Outperforming LRU with an Adaptive Replacement Cache Algorithm (IEEE Computer, 2004)](https://ieeexplore.ieee.org/document/1297303)
- [L. A. Belady, A Study of Replacement Algorithms for a Virtual-Storage Computer (IBM Systems Journal, 1966)](https://ieeexplore.ieee.org/document/5388441)
