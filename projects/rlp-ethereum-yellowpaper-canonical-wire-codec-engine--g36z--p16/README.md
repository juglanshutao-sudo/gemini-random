# Ethereum Yellow Paper RLP 规范线协议编解码引擎

- **批次与槽位**：`20261231-g36z` / `P16`
- **类别**：`G`（探索研发：`False`，真实需求：`False`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`src/rlp_codec.py`

## 项目简介

零依赖纯 Python 实现 Ethereum Yellow Paper Appendix B 规范 RLP 编解码器，严格拒绝非规范前导零、冗余短前缀、超长编码与尾随垃圾字节，并内置测试向量与 CLI 编解码工具。

## 核心机制与 V2 整改亮点

V2 在 `decode()` 中支持 `memoryview`/`bytearray` 缓冲协议并显式拒绝 `str` 输入，在 `encode()` 中保持严格规范整数/字节串/嵌套列表序列化与往返一致性校验。

## 快速运行与复验

```bash
PYTHONPATH=. python3 -m unittest discover -s tests
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://github.com/msgpack/msgpack-python
- https://github.com/rapidfuzz/RapidFuzz
- https://github.com/grantjenks/python-sortedcontainers

**差距分析**：msgpack-python 面向通用二进制序列化而不具备区块链共识层唯一规范编码约束；本引擎严格落实 Yellow Paper Appendix B 规范性拒绝规则与零依赖可审计实现。

## 真实需求证据

- N/A（探索/基础算法/交互类项目）

## 评审与验收摘要

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查**：`not_applicable_cli_engine`
- **整改结论**：R5 指出 decode() 不支持 memoryview 且对 str 报非直观错误。V2 扩展 bytes-like 缓冲协议支持并显式拒绝 str，补充边界单测通过。
