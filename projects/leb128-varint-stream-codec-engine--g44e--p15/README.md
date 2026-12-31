# LEB128 (DWARF/Wasm) 无符号与有符号变长整数流编解码引擎

- **批次与槽位**：`20270101-g44e` / `P15`（分类 `G`）
- **入口文件**：`src/leb128_codec.py`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查状态**：`not_applicable_library_engine`

## 项目概述

面向 DWARF 调试信息与 WebAssembly 二进制格式的零依赖 ULEB128 / SLEB128 变长整数流式编解码引擎，支持自定义 `max_bits` 位宽上限、截断流检测、超长非规范编码（overlong）校验及大整数批量打包解包。

## 核心机制与 V2 整改亮点

V2 修复 `decode_sleb128` 在流式读取过程中未实时执行 `max_bits` 字节数与末字节符号扩展位合法性校验的漏洞（R5 P1），防止恶意超长延续位字节流触发无界读取，并补齐 32/64-bit Wasm 边界回归单测。

## 实测结论与关键能力

- **规范对齐**：完整支持 ULEB128 / SLEB128 单值与流式偏移解码，在 `max_bits` 约束下实时拒绝超长延续位流与非法末字节高位。
- **测试覆盖**：覆盖 0、±1、±63、±64、INT32/INT64 极值、截断 EOF 与超长恶意输入。

## 真实参照项目与差距分析

- **[WebAssembly Binary Format Spec](https://github.com/WebAssembly/spec)**：严格规定 32/64-bit LEB128 最大字节数（5/10 字节）与末字节未使用位必须符合符号扩展；本项目完整对齐该规范。
- **[gimli-rs/leb128 (Rust)](https://github.com/gimli-rs/leb128)**：DWARF 生态经典 Rust 实现；本项目在纯 Python 中提供流式偏移解码与非规范编码拒绝。
- **[LLVM `Support/LEB128.h`](https://github.com/llvm/llvm-project)**：编译器底层实现；本项目补充教学可读的位掩码逻辑与完整边界单元测试。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
