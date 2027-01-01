# 64 位位棋盘黑白棋与机动性-角点 Alpha-Beta 工作室

- **Batch / Slot**: `20270101-g46a` / `P11`
- **Category**: `B` | **Exploration**: `False` | **Real-Demand**: `False`
- **Entry Point**: `web/index.html`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

基于 64 位位棋盘（8 方向位掩码并行移位）实现的黑白棋引擎与交互工作室，结合角点权重、行动力差值与终局精确判胜的 Alpha-Beta 搜索。

## Core Mechanism & Verified V2 Results

V2 采纳 R5 整改：将终局胜负分提升至 `±10000 + diff` 消除与非终局启发式（最高 106）的重叠（P1），在 `best_move` 根节点维护 `alpha` 剪枝窗口并校验位棋盘重叠/越界（P1）；前端升级为真正 3-ply Alpha-Beta AI、增加终局胜负横幅与 HiDPI Canvas 适配（P2）。

## Reference Projects & Gap Analysis

- https://github.com/abulmo/edax-reversi
- https://github.com/Nyanyan/Egaroucid
- https://github.com/kartikkukreja/blog-codes

**Gap Analysis**: 相较 Edax/Egaroucid 冠军级引擎，本项目以零依赖清晰呈现 64 位位棋盘与 Alpha-Beta 剪枝，未内置开局库、置换表与终局 14 步完全搜索。

## Adversarial Review & Verification

- **Review Coverage**: 1 independent reviewer (R5 Interactive Studios & Systems QA)
- **Review Summary**: R5 发现终局分与启发式分值重叠、根节点未收窄 alpha、前端 AI 仅 1-ply 贪心及缺终局提示。V2 全部修复并通过 2/2 单测与 `node --check`。
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
