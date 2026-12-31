# ASCII85 / Adobe Base85 / ZeroMQ Z85 流式二进制编解码引擎

- **批次 / 槽位**：`20270101-g42c` / `P14`
- **类别**：`E`（探索研发：`False`，真实需求：`False`）
- **入口**：`src/base85_codec.py`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

零依赖纯 Python 实现的 Adobe ASCII85（含 z 全零与 y 全空格压缩）、ZeroMQ Z85（RFC 32 标准向量）及增量分块流式编解码器，支持任意字节切分边界的无损还原与严格溢出检测。

## 核心机制与 V2 实测结果

V2 补齐了 R5 指出的增量流式编解码器 Ascii85StreamEncoder / Ascii85StreamDecoder 与 btoa 'y' 全空格缩写支持，并修正定界符校验顺序使畸形含空格定界符 '< ~z~ >' 被严格拒绝。

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://github.com/msgpack/msgpack-python
- https://github.com/apache/avro
- https://github.com/grantjenks/python-sortedcontainers

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- 无（非真实需求安全审计配额项）
