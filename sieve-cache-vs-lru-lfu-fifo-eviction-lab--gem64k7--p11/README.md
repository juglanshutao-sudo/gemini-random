# SIEVE (NSDI 2024) vs LRU / LFU / FIFO 缓存淘汰策略 12 种子多工况探索实验

- **项目编号**：`sieve-cache-vs-lru-lfu-fifo-eviction-lab--gem64k7--p11`
- **所属批次**：`20261231-gem-64k7`（槽位 `P11`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **状态**：已完成（V3）
- **入口文件**：`experiment.py`

## 项目概述

在容量 C=256、键空间 U=2048、15,000 请求与 12 种子下，对比 SIEVE 与 LRU/LFU/FIFO 在平稳 Zipf、20% 扫描污染与热点突变 3 种工况下的失效率。实测平稳 Zipf 下 SIEVE=31.30% 显著优于 LRU=36.73%（t=-54.89）；扫描污染下 SIEVE=46.51% 显著优于 LRU=54.07%（t=-68.99）并与 LFU 持平；热点突变下 SIEVE=36.73% 显著优于 LFU=42.66%（t=-9.47）但与 LRU 无显著差异（t=-0.63）。官方结论：有条件成立。

## 官方实验结论

- **结论标签**：`有条件成立`
- **独立评审人数**：3 名（A/B/C 全覆盖）

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全覆盖审核：评审员 C 评 PASS（确认图表清晰无重叠、结论诚实）；评审员 A/B 评 PASS_WITH_FIXES（核验 SIEVE 算法忠实还原 NSDI 2024 伪代码与 12 种子统计准确，建议删除未使用的 import random 并解释扫描污染场景下 SIEVE 与 LFU 失效率一致的原因）。
- **V3**：已清理未使用的 import random 并在 verdict_note 中明确阐释扫描污染下 SIEVE 与 LFU 均快速淘汰单次扫描键并收敛至相同热点集合的机理，重跑 12 种子完全复现。官方结论保持“有条件成立”。

## 参考资料

- [Zhang, Y. et al. (2024) — SIEVE is Simpler than LRU: an Turn-Key Eviction Algorithm for Web Caches, USENIX NSDI 2024](https://www.usenix.org/conference/nsdi24/presentation/zhang-yazhuo)
- [Megiddo, N. & Modha, D. S. (2003) — ARC: A Self-Tuning, Low Overhead Replacement Cache, USENIX FAST 2003](https://www.usenix.org/conference/fast-03/arc-self-tuning-low-overhead-replacement-cache)
- [Breslau, L. et al. (1999) — Web Caching and Zipf-like Distributions: Evidence and Implications, IEEE INFOCOM 1999](https://doi.org/10.1109/INFCOM.1999.749260)
