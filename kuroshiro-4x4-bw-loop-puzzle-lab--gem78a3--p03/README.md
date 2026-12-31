# Kuroshiro (黑白棋子回路) 4×4 逻辑谜题实验室

- **项目编号**：`kuroshiro-4x4-bw-loop-puzzle-lab--gem78a3--p03`
- **所属批次**：`20270101-gem-78a3`（P03）
- **类别**：B · 组合逻辑谜题与求解验证
- **当前阶段**：V3（已完成）
- **独立评审人数**：1

## 项目简介

Nikoli 风格 Kuroshiro（黑白交替转向回路）4×4 交互谜题与 Python 穷举唯一解验证器（verify_kuroshiro.py），严格验证内置关卡 KS-1（唯一解，长度 16）与 KS-2（唯一解，长度 12）的回路连通性、黑格必转弯与白格必直行规则。

## V3 评审修复与复验记录

独立评审通过并复跑 `verify_kuroshiro.py`：KS-1（SOLUTIONS=1, LEN=16）与 KS-2（SOLUTIONS=1, LEN=12）均严格唯一解。

## 权威参照

- [Kuroshiro Rules — Nikoli / Puzzle Rules Archive](https://www.nikoli.co.jp/en/puzzles/)
- [Grandmaster Puzzles — Loop Puzzle Design Principles](https://www.gmpuzzles.com/blog/)
- [Puzz.link Open Logic Puzzle Engine](https://puzz.link/)
