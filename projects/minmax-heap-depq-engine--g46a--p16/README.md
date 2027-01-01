# Atkinson-Sack-Santoro-Strothotte 双端优先队列 Min-Max Heap 引擎

- **Batch / Slot**: `20270101-g46a` / `P16`
- **Category**: `G` | **Exploration**: `False` | **Real-Demand**: `False`
- **Entry Point**: `src/engine.py`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

基于 1986 年 Atkinson 等人经典论文实现的原地 $O(n)$ 建堆、$O(1)$ 查极值、$O(\log n)$ 双端弹出（`pop_min`/`pop_max`）Min-Max Heap 双端优先队列，内置 `-O` 安全不变式验证器。

## Core Mechanism & Verified V2 Results

V2 经 R5 全面审计确认核心算法零缺陷（含重复键、`size=1/2/3` 边界与 `python3 -O` 下显式 `ValueError` 不变式校验），按 R5 P2 建议补齐 `replace_min`、`replace_max` 与 `__bool__` 便捷接口，并新增全重复元素与小尺寸边界显式回归单测。

## Reference Projects & Gap Analysis

- https://github.com/boostorg/heap
- https://github.com/rust-lang/rust
- https://github.com/python/cpython

**Gap Analysis**: 相较 Boost.Heap 与 C++/Rust 标准库双端堆，本纯 Python 引擎零依赖提供原地建堆与可审计的 `-O` 安全不变式自检，未提供基于 key 句柄的任意元素删除（decrease/increase-key）。

## Adversarial Review & Verification

- **Review Coverage**: 1 independent reviewer (R5 Interactive Studios & Systems QA)
- **Review Summary**: R5 确认核心算法与 -O 安全验证器零缺陷，建议补齐 replace_min/replace_max/__bool__ 与显式小尺寸/重复键测试。V2 全部补齐并在常规与 `python3 -O` 模式下 2/2 通过。
- **Visual Verification**: `not_applicable_library`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
