# Tetroid 4×4 四连块字母分区逻辑谜题与回溯唯一解验证实验室

- **项目编号**：`tetroid-4x4-tetromino-region-puzzle-lab--gem112j9--p03`
- **所属批次**：`20270102-gem-112j9`（槽位 `P03`）
- **分类**：`B` — 逻辑谜题与组合求解实验室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`1`

## 项目简介

纯前端 4×4 Tetroid（LITS/四连块分区变体）交互谜题实验室，配套 Python 精确回溯求解器 verify_tetroid.py，内置 TD-1 与 TD-2 两道经全空间穷举证明唯一解（SOLUTIONS=1）的 4×4 关卡，实时判定 4 格连通性、I/L/O/S/T 形状识别与同型不相邻约束。

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：1 名独立评审（A）直接给出 PASS：确认 TD-1 与 TD-2 回溯求解唯一解（SOLUTIONS=1）且前端正则形状判定无误。
- **V3**：保持 V2 已通过版本，复跑 verify_tetroid.py 确认零回归。

## 权威参照（≥3）

- [Nikoli — LITS / Tetromino Division Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/lits/)
- [Puzzle Baron & Logic Masters — Tetromino Partition Puzzles](https://logic-masters.de/Raetselportal/)
- [Golomb, S. W. (1994) — Polyominoes: Puzzles, Patterns, Problems, and Packings](https://press.princeton.edu/books/paperback/9780691024448/polyominoes)
