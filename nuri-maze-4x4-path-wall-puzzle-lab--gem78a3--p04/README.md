# Nuri-Maze (涂黑迷宫) 4×4 唯一路径逻辑谜题实验室

- **项目编号**：`nuri-maze-4x4-path-wall-puzzle-lab--gem78a3--p04`
- **所属批次**：`20270101-gem-78a3`（P04）
- **类别**：B · 组合逻辑谜题与求解验证
- **当前阶段**：V3（已完成）
- **独立评审人数**：1

## 项目简介

Nikoli Nuri-Maze 4×4 交互谜题与 Python 穷举求解验证器（verify_nurimaze.py），强制校验 2×2 禁全黑/全白、白格连通、S→G 唯一简单路径且必经全部 ○ 标记与规避 △ 标记；NM-1（黑格 [4,6,9,15]）与 NM-2（黑格 [1,2,9,11,14,15]）均严格唯一解。

## V3 评审修复与复验记录

独立评审通过并复跑 `verify_nurimaze.py`：NM-1（SOLUTIONS=1, BLACKS=[4,6,9,15]）与 NM-2（SOLUTIONS=1, BLACKS=[1,2,9,11,14,15]）严格唯一解。

## 权威参照

- [Nuri-Maze Rules — Nikoli Puzzle Collection](https://www.nikoli.co.jp/en/puzzles/)
- [Puzz.link Nuri-Maze Interactive Format](https://puzz.link/rules.html?nurimaze)
- [Kendall, G. et al. — A Survey of NP-Complete Puzzles](https://www.cs.nott.ac.uk/~pszgmh/)
