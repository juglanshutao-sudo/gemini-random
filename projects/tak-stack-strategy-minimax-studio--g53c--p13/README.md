# Tak Stack-Road Strategy Engine, Alpha-Beta AI & Interactive HiDPI Canvas Studio

- **批次 / 槽位**: `20270102-g53c` / `P13`
- **类别**: `B` (交互式 Canvas / 基础系统引擎)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `2/2 unittest (-W error::ResourceWarning) + node --check`

## 项目简介
5x5 Tak abstract strategy engine supporting flat stones, standing walls, capstones (wall-flattening), carry-limit stack drops, road-victory BFS detection, alpha-beta AI opponent, and an interactive HiDPI Canvas studio.

## 核心发现与工程亮点
Enforces full Tak placement/movement rules (bounds, game-over guards, road connectivity across N-S / E-W edges) with a heuristic alpha-beta AI and playable Canvas interface for stone placement and stack movement.

## 真实优秀参照项目与差距分析
- **[Playtak.com (Official Community Tak Server)](https://www.playtak.com/)** — 差距分析：Online multiplayer server; not a self-contained offline Python+Canvas studio with embedded AI.
- **[Tak University / Cheapass Games Rules](https://ustak.org/play-beautiful-game-tak/)** — 差距分析：Rules specification without unit-tested road-detection and stack-drop engine.
- **[Taktician (Go Tak AI Engine)](https://github.com/nelhage/taktician)** — 差距分析：CLI Go engine without integrated browser Canvas visual board.

## 独立审查与 V2 修复摘要
R5 caught P0 static web stub and P1 missing AI + missing r,c bounds and game-over checks; V2 added bounds/game-over enforcement, heuristic alpha-beta best_move(), and full playable Canvas studio (2/2 unittest + node --check).

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
