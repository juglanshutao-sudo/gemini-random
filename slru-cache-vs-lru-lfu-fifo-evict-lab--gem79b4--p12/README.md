# Segmented LRU (SLRU 20/80) vs LRU / LFU / FIFO 缓存淘汰探索实验

- **项目编号**: `slru-cache-vs-lru-lfu-fifo-evict-lab--gem79b4--p12`
- **所属批次**: `20270101-gem-79b4` (`P12`, 类别 `E`)
- **探索研发**: 是 | **真实需求证据**: 否 | **独立评审数**: 3
- **官方结论标签**: **有条件成立**

## 项目简介
12 种子可复现缓存淘汰对照实验，真实结论为「有条件成立」：SLRU 在全部 3 类负载均显著击败 LRU 与 FIFO（扫描污染 45.032% vs LRU 33.768%, t=+104.061），且在工作集相变下大幅超越 LFU（71.806% vs 51.457%, t=+28.951），但在平稳 Zipf 与扫描下略低于纯 LFU。

## 可证伪假设与失败判据
- **假设**: 假设 H1：在 cap=64、6000 次访问的三类缓存轨迹（平稳 Zipf、周期性顺序扫描污染、热点工作集相变）中，SLRU (20/80) 命中率可全面显著超越 LRU、LFU 与 FIFO。
- **失败判据**: 若 SLRU 仅在扫描污染下显著击败 LRU/FIFO 并在工作集相变下显著击败 LFU，但在平稳 Zipf/扫描下略逊于静态 LFU，则判定为「有条件成立」。
- **12 种子实测结论**: `有条件成立`（详见 `results.json` 与 `benchmark_plot.png`）

## 验证与运行方式
- 入口文件: `experiment.py / results.json / benchmark_plot.png`
- 验证命令: `python3 experiment.py`

## V2 独立评审与 V3 修复复验
三名独立评审（Reviewer-A/B/C）均给 PASS_WITH_FIX → V3 已补齐 cap<=1 防护、删除冗余 prob_cap 死代码、补充 t_slru_vs_fifo 与显式相变胜出判定，图表视觉检查通过。

## 权威参照
- [Karedla, Love, Wherry (1994) — Caching Strategies to Improve Disk System Performance (SLRU, IEEE Computer)](https://ieeexplore.ieee.org/document/268884)
- [Einziger, Friedman, Manes (2017) — TinyLFU: A Highly Efficient Cache Admission Policy](https://arxiv.org/abs/1512.00727)
- [Wikipedia — Cache Replacement Policies (SLRU / LRU / LFU)](https://en.wikipedia.org/wiki/Cache_replacement_policies)
