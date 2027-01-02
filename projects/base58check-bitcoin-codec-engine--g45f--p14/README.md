# 比特币 Base58 与 Base58Check（双 SHA-256）零依赖编解码引擎

- **批次 / 槽位**：`20270101-g45f` / `P14`
- **分类**：`E`（探索研发：`False`，真实需求：`False`）
- **入口**：`src/engine.py`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

严格遵循比特币协议规范的零依赖 Base58 与 Base58Check（版本字节 + 载荷 + 4 字节双 SHA-256 校验和）编解码引擎，完整保留前导零字节与 `1` 字符映射并通过创世区块 P2PKH 向量验证。

## 核心机制与 V2 整改结论

V2 在 `b58check_encode` 中显式拦截 `bool` 伪装版本号及非字节载荷（R5 P1），并补充空载荷（version=0）、最大版本字节（0xFF）、越界版本与类型错误回归单测（R5 P2）。

## 真实参照项目与差距分析

- https://github.com/bitcoin/bitcoin
- https://github.com/keis/base58
- https://github.com/petertodd/python-bitcoinlib

**差距分析**：对比 `keis/base58` 与 `python-bitcoinlib`，本引擎零第三方依赖且显式区分版本字节接口，适合嵌入式审计或教学验证场景。

## 独立对抗评审与验收

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive Studios & Systems QA)
- **评审与整改摘要**：R5 验证创世地址、前导零、空白拒绝与坏校验和均正确，指出 `b58check_encode(True, ...)` 未拒绝 `bool` 及边界单测可补强。V2 全部修复。
- **视觉验证状态**：`not_applicable_cli_tool`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
