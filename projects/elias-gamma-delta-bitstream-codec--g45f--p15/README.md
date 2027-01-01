# MSB-First 比特流与 Elias Gamma / Delta / Golomb-Rice 通用整数编解码引擎

- **批次 / 槽位**：`20270101-g45f` / `P15`
- **分类**：`G`（探索研发：`False`，真实需求：`False`）
- **入口**：`src/engine.py`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

面向倒排索引差值压缩与无损熵编码的零依赖 MSB-First 比特流读写器及 Elias Gamma、Elias Delta、Golomb-Rice 三大通用前缀码编解码引擎，支持截断流 `EOFError` 精确检测。

## 核心机制与 V2 整改结论

V2 在 `BitWriter.write_bits` 与 `BitReader.read_bits` 中增加负位宽 `width < 0` 拒绝校验（R5 P2），并在全部编码入口拦截 `bool` 参数（R5 P1），补充全零/全一截断与异常输入回归单测。

## 真实参照项目与差距分析

- https://github.com/facebook/zstd
- https://github.com/lemire/FastPFor
- https://github.com/xiph/flac

**差距分析**：FLAC（Golomb-Rice）与 FastPFor 以 C/C++ SIMD 追求吞吐；本项目提供清晰可读且带精确比特计数与截断保护的纯 Python 参考实现。

## 独立对抗评审与验收

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive Studios & Systems QA)
- **评审与整改摘要**：R5 验证三类编码在空列表、极值、k=0 与截断流下均精确往返，指出负位宽静默吞掉与 `bool` 参数未拦截。V2 全部修复。
- **视觉验证状态**：`not_applicable_cli_tool`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
