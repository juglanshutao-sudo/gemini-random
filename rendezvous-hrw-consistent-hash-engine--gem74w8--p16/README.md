# P16 · Rendezvous (HRW) 加权一致性哈希与 Top-K 副本路由引擎

- **项目 ID**：`rendezvous-hrw-consistent-hash-engine--gem74w8--p16`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：E · 分布式系统与核心算法工程引擎
- **状态**：已完成（V3）
- **独立评审人数**：1 名
- **入口文件**：`hrw_hash.py`
## 项目简介

基于 Thaler & Ravishankar (1998) Highest Random Weight（HRW）与 BLAKE2b 的零外部依赖一致性哈希路由引擎，支持加权节点、Top-K 副本选择与最小扰动验证（8 节点 10,000 键分布最大偏差 4.56%，删节点仅迁移 12.10% 键且非删节点键 0 迁移，1:2:5 权重实测大节点占比 63.09%，2,000 次 16 节点路由耗时 23.00ms）。

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：独立评审员 A 评 PASS_WITH_MINOR：指出 64 位整数除以 (2^64+1) 在 IEEE 754 float64 下可能舍入为 1.0 触发 log(1.0)=0 除零隐患，add_node 未拦截 NaN/Inf，且 get_replicas 并列字典序方向与 get_node 相反。
4. **V3（修复与复验）**：改为严格落在 (0,1) 的 53 位尾数映射 u=((h>>11)+0.5)/2^53，增加 math.isfinite(weight) 校验，并统一 get_replicas 与 get_node 的并列升序规则（key=(-score, node)），自测与 NaN/Inf 边界回归全部通过。

## 运行方式

运行 `python3 hrw_hash.py --self-test` 验证均匀性、最小迁移与吞吐性能，或作为 Python 模块导入 `RendezvousHash`。

## 权威参考资料

- [Thaler, D. G. & Ravishankar, C. V. (1998) — Using Name-Based Mappings to Increase Hit Rates, IEEE/ACM Trans. Networking 6(1)](https://ieeexplore.ieee.org/document/663936)
- [Wikipedia — Rendezvous hashing](https://en.wikipedia.org/wiki/Rendezvous_hashing)
- [IETF RFC 7693 — The BLAKE2 Cryptographic Hash and Message Authentication Code (MAC)](https://datatracker.ietf.org/doc/html/rfc7693)
