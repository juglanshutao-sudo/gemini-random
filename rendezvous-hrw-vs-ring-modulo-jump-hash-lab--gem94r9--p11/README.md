# Rendezvous (HRW) 哈希 vs 一致性哈希环 / Jump / 取模分片 12 种子对照实验

- **项目 ID**：`rendezvous-hrw-vs-ring-modulo-jump-hash-lab--gem94r9--p11`
- **批次**：`20270101-gem-94r9`（槽位 `P11` / 分类 `D - 探索性算法与系统基准实验`）
- **入口文件**：`experiment.py`
- **独立评审数**：3 名
- **官方结论**：`有条件成立`

## 项目简介

12 种子配对 t 检验（df=11, t_crit=2.201, N=32 节点, 10,000 keys/种子）：HRW 负载均衡变异系数 CV=0.0661 显著优于 150 虚拟节点哈希环（0.1107, t=-17.52），内部节点移除迁移率 3.13% 贴合理论最优 1/N=3.125% 并远优于 Jump 重编号（59.16%, t=-335.56）与取模（96.92%），但 O(N) 扫描延迟达哈希环 21.5x（23.09 vs 1.07 μs/key，超过 5x 阈值）；官方结论：有条件成立。

## V3 评审修复与复验记录

3 名独立评审（A/B/C）全部 PASS；响应细化建议在延迟检验输出中补齐 significant 布尔字段，提升图表脚注间距并标注精确理论线 1/N (3.125%)，视觉复核零遮挡。

## 权威参照

- [D. G. Thaler & C. V. Ravishankar, Using Name-Based Mappings to Increase Hit Rates (IEEE/ACM Trans. Networking, 1998)](https://ieeexplore.ieee.org/document/661108)
- [D. Karger et al., Consistent Hashing and Random Trees (ACM STOC, 1997)](https://dl.acm.org/doi/10.1145/258533.258660)
- [J. Lamping & E. Veach, A Fast, Minimal Memory, Consistent Hash Algorithm (arXiv:1406.2294, 2014)](https://arxiv.org/abs/1406.2294)
