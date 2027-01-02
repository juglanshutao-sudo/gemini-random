# Santorini 3D-Tower Alpha-Beta Minimax Engine & Interactive HiDPI Canvas Studio

- **批次 / 槽位**: `20270102-g53c` / `P12`
- **类别**: `B` (交互式 Canvas / 基础系统引擎)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `2/2 unittest (-W error::ResourceWarning) + node --check`

## 项目简介
5x5 Santorini tower-building strategy engine with 0-3 level climbing, level-4 domes, true multi-ply alpha-beta minimax with heuristic move ordering, and an interactive HiDPI Canvas studio with step-by-step worker move + build controls and AI opponent.

## 核心发现与工程亮点
Upgraded from 1-ply greedy truncation to true depth-parameterized alpha-beta search with tactical move ordering (level-3 wins, ascent, center control), enforcing legal move+build validation and interactive Human-vs-AI Canvas play.

## 真实优秀参照项目与差距分析
- **[BoardGameArena Santorini](https://boardgamearena.com/gamepanel?game=santorini)** — 差距分析：Closed online client without inspectable alpha-beta search or heuristic move ordering.
- **[Santorini Rules (Roxley Games)](https://roxley.com/products/santorini)** — 差距分析：Physical board game ruleset without software AI or Canvas visualization.
- **[AlphaZero-General Santorini Implementations](https://github.com/suragnair/alpha-zero-general)** — 差距分析：Heavy neural-net training framework rather than instant zero-dependency alpha-beta + Canvas studio.

## 独立审查与 V2 修复摘要
R5 caught P0 static web stub, P0 1-ply best_move ignoring depth with blind [:28] truncation, and P1 apply() skipping legality checks; V2 implemented true multi-ply alpha-beta with move ordering, strict apply() validation, and full Canvas studio.

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
