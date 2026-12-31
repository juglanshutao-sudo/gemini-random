# RFC 6962 Merkle 哈希树包含性证明与一致性校验内核引擎

- **项目 ID**：`merkle-hash-tree-proof-engine--gem63j6--p16`
- **所属批次**：`20261231-gem-63j6`（槽位 `P16`）
- **类别**：E · 算法数据结构与高性能内核引擎
- **入口文件**：`merkle_tree.py`
- **独立评审人数**：1

## 项目简介

纯 Python 零第三方依赖实现 RFC 6962 Section 2.1 Certificate Transparency 规范的 Merkle Hash Tree 引擎：严格执行 0x00（叶子）/ 0x01（内部节点）域分离防二阶原像攻击，支持 O(log n) 审计包含性证明（inclusion proof）、根重构校验与跨版本追加一致性验证。全覆盖 n=0..33 与规范递归公式逐字节零偏差（mismatches=0），2,000 叶子建树 1.80ms、200 次包含性证明验证 1.33ms。

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：独立评审员 A 评 APPROVE：完整核验 n=0..33 与 RFC 6962 递归定义逐字节匹配、0x00/0x01 域分离防碰撞测试、篡改样本拒绝测试以及 2,000 叶子性能基准（1.80ms/1.33ms）。
- **V3**：完成元数据与文档归档，通过全仓合规校验。

## 参考资料

- [IETF RFC 6962 — Certificate Transparency (Section 2.1: Merkle Hash Trees)](https://datatracker.ietf.org/doc/html/rfc6962#section-2.1)
- [Merkle, R. C. (1987) — A Digital Signature Based on a Conventional Encryption Function, CRYPTO '87](https://link.springer.com/chapter/10.1007/3-540-48184-2_32)
- [Python Standard Library Documentation — hashlib (SHA-256)](https://docs.python.org/3/library/hashlib.html)
