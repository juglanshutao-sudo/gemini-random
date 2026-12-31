# Simple Loop 4×4 格点单回路谜题与唯一解验证实验室

- **项目编号**：`simple-loop-4x4-grid-puzzle-lab--gem60f3--p03`（20261231-gem-60f3 · P03）
- **所属类别**：B · 逻辑格点谜题与唯一解验证实验室
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：已完成（V3）

## 项目简介

面向经典 Nikoli Simple Loop 规则的 4×4 交互式单回路谜题实验室，配套独立 Python 精确回溯求解器 `verify_simple_loop.py`，实证内置关卡 SL-1（黑格 {0,6}）与 SL-2（黑格 {0,9}）均满足严格唯一解（SOLUTIONS=1）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：独立评审员 A 评定 PASS：Python 回溯求解器实测 SL-1 与 SL-2 均严格返回 SOLUTIONS=1，前端边点击状态切换、连通度校验与回环判据逻辑一致。
- **V3（修复复验）**：复跑 `verify_simple_loop.py` 确认 SL-1/SL-2 严格唯一解，完成 V3 验收与元数据归档。

## 复验结果

运行 `python3 verify_simple_loop.py` 实测 SL-1 与 SL-2 均输出 `SOLUTIONS=1`。

## 权威参照（≥3）

- [Nikoli — Simple Loop (Single Loop) Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/)
- [Grandmaster Puzzles — Simple Loop Rules & Solving Techniques](https://www.gmpuzzles.com/blog/simple-loop-rules-and-info/)
- [Knuth, D. E. — The Art of Computer Programming Vol. 4A (Hamiltonian Cycles on Grid Graphs)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
