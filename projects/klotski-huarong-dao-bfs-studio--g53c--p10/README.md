# Klotski (Huarong Dao) Shortest-Path BFS Solver & Interactive HiDPI Canvas Studio

- **批次 / 槽位**: `20270102-g53c` / `P10`
- **类别**: `B` (交互式 Canvas / 基础系统引擎)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `2/2 unittest (-W error::ResourceWarning) + node --check`

## 项目简介
Canonical symmetry-pruned BFS shortest-path solver for Klotski / Huarong Dao sliding-block puzzles paired with an interactive HiDPI HTML5 Canvas studio supporting click-to-select, directional/arrow moves, preset switcher, real-time BFS hint, and auto-solve animation.

## 核心发现与工程亮点
Solves classic Huarong Dao opening configurations with exact minimal step count via canonical shape-signature hashing (6 steps on mini-escape preset) and runs live BFS hint/auto-solve inside the interactive Canvas studio.

## 真实优秀参照项目与差距分析
- **[GNOME Klotski](https://wiki.gnome.org/Apps/Klotski)** — 差距分析：Desktop GTK game without built-in live BFS shortest-path hint or canonical state-space explorer.
- **[Klotski BFS Canonical Solver (K. H. Rosen / algorithmic demos)](https://en.wikipedia.org/wiki/Klotski)** — 差距分析：Algorithmic description without playable HiDPI web studio + Python verified test suite.
- **[Huarong Dao Web Puzzles](https://github.com/topics/klotski)** — 差距分析：Most web clones lack exact optimal-step BFS hints and symmetry-pruned state encoding.

## 独立审查与 V2 修复摘要
R5 caught P0 static web stub and P1 missing bid/max_states validation; V2 built full interactive Canvas game with live JS BFS solver/auto-play and added strict Python input guards (2/2 unittest + node --check).

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
