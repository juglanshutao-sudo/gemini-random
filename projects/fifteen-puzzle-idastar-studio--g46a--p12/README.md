# 15 数码可解性奇偶校验与可采纳线性冲突 IDA* 工作室

- **Batch / Slot**: `20270101-g46a` / `P12`
- **Category**: `B` | **Exploration**: `False` | **Real-Demand**: `False`
- **Entry Point**: `web/index.html`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

实现 15 数码置换逆序奇偶可解性校验、Hansson-Mayer-Yung 可采纳曼哈顿+线性冲突启发式与 IDA* 最优求解器，配套防回退洗牌与实时启发式 HUD 的 Canvas 交互界面。

## Core Mechanism & Verified V2 Results

V2 根治 R5 发现的两大 P0 缺陷：将过度计数的两两逆序线性冲突重写为标准可采纳最小移除图算法（`[4,3,2,1]` 精确返回 14 而非 20），并在 `web/app.js` 点击处理中增加 `0..3` 边界护栏防止 `board[-1]` 写入 `undefined`；同时将 `bound < 80` 修正为 `bound <= 80` 覆盖 15 数码上帝之数 80、`validate_board` 拒绝布尔值、前端同步展示线性冲突并禁止洗牌即时回退。

## Reference Projects & Gap Analysis

- https://github.com/asarandi/n-puzzle
- https://github.com/korf/idastar
- https://github.com/aimacode/aima-python

**Gap Analysis**: 相较基于 6-6-3 模式数据库（PDB）的 C++ 15 数码求解器，本纯 Python IDA* + 可采纳线性冲突适用于中浅步数（<=35 步）即时最优求解，极深 60–80 步实例受限于启发式下界紧度。

## Adversarial Review & Verification

- **Review Coverage**: 1 independent reviewer (R5 Interactive Studios & Systems QA)
- **Review Summary**: R5 捕获线性冲突不可采纳（P0）与前端点击越界破坏棋盘（P0），以及 bound<80 漏掉 80 步解和布尔值绕过校验（P1）。V2 全部修复并通过 2/2 单测与 `node --check`。
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
