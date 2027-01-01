# 以太坊黄皮书 Hex-Prefix Merkle Patricia Trie (MPT) 状态根与存在/不存在证明引擎

- **项目编号**：`merkle-patricia-trie-proof-engine--gem93q8--p16`（批次 `20270101-gem-93q8` / 槽位 `P16`）
- **类别**：`E` — 非线性动力学、混沌吸引子与加密数据结构
- **入口文件**：`mpt_engine.py`
- **独立评审数**：1 名独立只读子智能体评审
- **状态**：已完成（V3 复验通过）

## 项目简介

纯标准库实现支持 Hex-Prefix 编码、Leaf/Extension/Branch 路径压缩、插入顺序无关状态根及存在/不存在 Merkle 证明验证的 MPT 引擎，通过 2,000 步随机插入/更新/删除模糊测试与篡改拒绝校验。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 1 名独立子智能体逐行代码与实验评审。
- **V3**：根据 Reviewer B 建议，在 hp_decode 中严格强制规范 HP 标志位 (flag ∈ {0,1,2,3}) 及偶数长度零填充半字节约束，并在 --self-test 中新增非规范字节拒绝断言。

## 真实权威参照

- [G. Wood, Ethereum: A Secure Decentralised Generalised Transaction Ledger (Yellow Paper, Appendix C & D)](https://ethereum.github.io/yellowpaper/paper.pdf)
- [Ethereum Official Documentation: Merkle Patricia Trie](https://ethereum.org/en/developers/docs/data-structures-and-encoding/patricia-merkle-trie/)
- [go-ethereum (geth) Trie Reference Implementation](https://github.com/ethereum/go-ethereum/tree/master/trie)
