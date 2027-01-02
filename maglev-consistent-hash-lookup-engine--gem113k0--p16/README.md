# P16 · Google Maglev 一致性哈希查找表（素数置换表）引擎与扰动基准工具

- **项目 ID**: `maglev-consistent-hash-lookup-engine--gem113k0--p16`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `C` — 分布式系统与高性能基础算法
- **入口文件**: `maglev_hash.py`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `1`

## 项目简介

纯 Python 复现 Google Maglev (NSDI 2016) 一致性哈希素数查找表算法（M=65537），支持任意后端集合双哈希置换填充与 O(1) 路由查询；实测构建 43.32 ms、10,000 次路由 6.84 ms、槽位极差 1、移除 1/10 后端仅 9.93% 键迁移（理论下界 10%）、键分布变异系数 CV=0.0342。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（B）给出 PASS：Maglev 素数置换表填充、极差 ≤1、迁移率 9.93% 与低 CV 分布均完整通过核验。
- **V3**: 保留经验证的引擎实现并完成最终元数据与目录归档。

## 权威参照（≥3）

- [Eisenbud, D. E. et al. (2016) — Maglev: A Fast and Reliable Software Network Load Balancer (USENIX NSDI)](https://www.usenix.org/conference/nsdi16/technical-sessions/presentation/eisenbud)
- [Karger, D. et al. (1997) — Consistent Hashing and Random Trees (ACM STOC)](https://doi.org/10.1145/258533.258660)
- [Envoy Proxy Documentation — Maglev Load Balancer](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/load_balancers#maglev)
