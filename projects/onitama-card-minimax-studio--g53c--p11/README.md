# Onitama Martial Arts Card-Rotation Alpha-Beta AI & Interactive HiDPI Canvas Studio

- **批次 / 槽位**: `20270102-g53c` / `P11`
- **类别**: `B` (交互式 Canvas / 基础系统引擎)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `2/2 unittest (-W error::ResourceWarning) + node --check`

## 项目简介
Complete Onitama 5x5 tactical board engine with rotating 5-card movement pool, Way of the Stone / Way of the Stream win detection, alpha-beta minimax AI, and an interactive HiDPI Canvas studio with playable card selection and AI opponent.

## 核心发现与工程亮点
Validates all card-relative move vectors, swaps used cards through the side-card slot deterministically, and evaluates tactical master-capture and temple-arch threats via alpha-beta search in both Python and browser JS.

## 真实优秀参照项目与差距分析
- **[BoardGameArena Onitama](https://boardgamearena.com/gamepanel?game=onitama)** — 差距分析：Online multiplayer platform; not an offline open-source alpha-beta minimax engine + Canvas studio.
- **[Onitama Rules (Arcane Wonders)](https://www.arcanewonders.com/product/onitama/)** — 差距分析：Tabletop rulebook without programmable AI search or move-legality unit tests.
- **[GitHub Onitama AI Engines](https://github.com/topics/onitama)** — 差距分析：Typically CLI-only or framework-heavy; lacks zero-dependency Python+Canvas dual parity.

## 独立审查与 V2 修复摘要
R5 caught P0 static web stub and P1 missing move legality check in apply(); V2 enforced strict move validation in apply() and delivered a full playable Canvas studio vs alpha-beta AI (2/2 unittest + node --check).

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
