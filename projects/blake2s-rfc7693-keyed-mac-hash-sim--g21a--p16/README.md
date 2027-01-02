# RFC 7693 BLAKE2s 哈希与密钥 MAC 仿真器

- **批次 / 槽位**: `20261230-g21a` / `P16`
- **分类**: `G` ｜ **探索研发**: `False` ｜ **真实需求**: `False`
- **入口**: `src/blake2s_rfc7693.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `not_applicable_cli_only`

## 简介

零依赖纯 Python 从头实现 RFC 7693 BLAKE2s-256 哈希与密钥 MAC，支持 1–32 字节输出、8 字节 salt/person 参数块与流式增量更新接口。

## 核心机制

严格实现 10 轮 G 混合压缩与参数块异或，通过 0/1/63/64/65/128/129 字节边界与 hashlib.blake2s 逐字节对拍。

## V2 基准与测试结果

官方 RFC 7693 "abc" 测试向量精确匹配，全部边界长度、摘要长度、密钥及 salt/person 组合与 stdlib hashlib 零差异。

## V2 独立对抗评审整改摘要

- 新增流式 BLAKE2s 类及 RFC 7693 salt/person 参数块支持。
- 扩展测试覆盖全部块边界、输出长度与越界异常校验。

## 参考项目与文献

- https://www.rfc-editor.org/info/rfc7693/
- https://datatracker.ietf.org/doc/html/RFC7693
- https://www.blake2.net/
- https://www.blake2.net/blake2.pdf
