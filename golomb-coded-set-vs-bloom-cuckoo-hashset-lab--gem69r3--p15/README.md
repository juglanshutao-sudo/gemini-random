# P15 · Golomb-Coded Set (BIP-158) 对比 Bloom / Cuckoo / HashSet 空间-延迟权衡探索实验

- **项目 ID**：`golomb-coded-set-vs-bloom-cuckoo-hashset-lab--gem69r3--p15`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：D · 探索性算法基准、可证伪假设与统计实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **官方实验结论**：`有条件成立`

## 简介

探索研发项目（12 种子，n=3,400 对齐 1,024 桶 83.0% 公平负载，目标 FPR=2^-10≈0.98‰，df=11 配对 t 检验）：对比 BIP-158 Golomb-Coded Set 与 Bloom、Cuckoo 及理想 64-bit HashSet。GCS 空间仅 11.58 BPE，显著优于 Bloom (14.43 BPE) 与公平负载 Cuckoo (15.66 BPE)，但 4,000 键批量查询耗时 (6.60ms) 显著慢于 Cuckoo (3.35ms) 与 HashSet (0.18ms)，官方结论：有条件成立。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）交叉审计：指出 V1 中 n=2,000 导致 2 的幂次桶 CuckooFilter 出现 48.83% 负载悬崖（虚高至 26.62 BPE），且 HashSet 64b 应明确标注为理论理想下界并说明 GCS 批量解码摊销口径。
- **V3**：将实验规模调整为 n=3,400 使 CuckooFilter 对齐 1,024 桶（83.0% 真实公平负载，空间降至 15.66 BPE），标注 HashSet (64b ideal) 并在 results.json 明确批量解码摊销说明，重跑 12 种子并视觉复验三联图，GCS 仍以 11.58 BPE 显著胜出且查询慢于 Cuckoo，诚实维持「有条件成立」。

## 参考资料

- [Bitcoin BIP-158 — Compact Block Filters for Light Clients (Golomb-Rice Coded Sets)](https://github.com/bitcoin/bips/blob/master/bip-0158.mediawiki)
- [Fan, B. et al. (2014) — Cuckoo Filter: Practically Better Than Bloom, ACM CoNEXT 2014](https://doi.org/10.1145/2674005.2674994)
- [Putze, F., Sanders, P. & Singler, J. (2009) — Cache-, Hash-, and Space-Efficient Bloom Filters, ACM JEA 14](https://doi.org/10.1145/1498698.1594230)
