# 独立对抗评审与 V0–V3 迭代日志 (P16)

- **项目**: `protobuf-varint-zigzag-wire-codec-engine--g37a--p16`
- **批次**: `20261231-g37a`
- **评审覆盖**: 1 independent adversarial reviewer (R5 Interactive/Systems QA)

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/msgpack/msgpack-python
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/numpy/numpy

- **差距分析**: 官方 protobuf 运行时依赖代码生成与 C 扩展；本引擎提供轻量透明、可教学与可嵌入协议逆向/测试的纯 Python Wire Format 规范实现。

## 2. 独立对抗评审发现与 V2 整改闭环
- **核心发现与修复**: R5 发现 `bool` 被当作 `int` 静默编码（P0）、非规范过长 Varint 未拒绝与 `zigzag_decode` 无上界校验（P1）。V2 全部修复并补充边界单测通过。
- **核心实现更新**: 严格遵循 Protobuf 二进制线缆规范实现字段标签与类型编解码；V2 拦截 Python `bool` 伪装为 `int`（P0）、拒绝超过 10 字节或非规范尾零过长 Varint 编码（P1）并对 `zigzag_decode` 施加 64 位无符号边界校验。

## 3. V3 验收核验
- **单元测试**: `PASS`
- **视觉/运行核验**: `not_applicable_python_engine`
- **交付状态**: `completed_local_pending_remote_push`（受沙箱无 GitHub PAT 限制，完整多分支本地仓库已打包交付）
