# 域隔离 SHA-256 Merkle 树与 O(log n) 包含性证明引擎

- **批次 / 槽位**：`20261231-gem-72u6` / `P16`
- **分类**：E · 密码学数据结构与可验证工程引擎
- **状态**：已完成（`V3`）
- **独立评审数**：1 名
- **入口文件**：`merkle_tree.py`

## 项目简介

纯 Python 标准库零依赖 SHA-256 Merkle 树与 O(log n) 包含性证明引擎：采用 RFC 6962 风格 0x00/0x01 域隔离前缀抵御第二原像攻击，结合 Bitcoin 风格奇数层末节点复制构树；通过 8 种树规模穷举证明、单比特篡改拒绝与 2,000 叶基准测试（构树 1.70 ms / 200 次验签 1.30 ms）。

## 实测验证结果

python3 merkle_tree.py 实测 sizes=8, domain_sep=OK, build_2000_ms=1.70, verify_200_ms=1.30。

## 独立评审与 V3 修复记录

- **V2 独立评审**：独立评审员 A 评 PASS_WITH_FIXES：指出实现采用 0x00/0x01 域隔离 + Bitcoin 风格奇数叶复制，而文件头将其笼统称为 RFC 6962 Merkle Tree（RFC 6962 §2.1 采用最大 2 的幂子树划分），要求诚实澄清设计差异。
- **V3 修复与复验**：更新模块与类文档字符串，明确区分 0x00/0x01 域隔离与 Bitcoin 风格奇数层复制实现，复验全量单元测试通过。

## 参考资料

- [IETF RFC 6962 — Certificate Transparency (Section 2.1 Merkle Hash Trees)](https://www.rfc-editor.org/rfc/rfc6962)
- [Merkle, R. C. (1987) — A Digital Signature Based on a Conventional Encryption Function, CRYPTO](https://link.springer.com/chapter/10.1007/3-540-48184-2_32)
- [NIST FIPS 180-4 — Secure Hash Standard (SHS)](https://csrc.nist.gov/pubs/fips/180-4/upd1/final)
