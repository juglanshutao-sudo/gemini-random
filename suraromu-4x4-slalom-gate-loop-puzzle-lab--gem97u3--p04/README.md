# Suraromu (Slalom) 4×4 顺序穿门单回路逻辑谜题实验室

- **项目编号**：`suraromu-4x4-slalom-gate-loop-puzzle-lab--gem97u3--p04`
- **所属批次**：`20270101-gem-97u3`（槽位 `P04`，分类 `B` · 经典纸笔逻辑谜题唯一解交互实验室）
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：`V3 已完成`

## 核心摘要

内置两道经 Python DFS 穷举验证唯一解（SOLUTIONS=1, EDGES=12）的 4×4 Suraromu 顺序穿门单回路谜题（SL-1、SL-2），完整校验起终点闭环、正交穿门方向（H/V）与 1→4 单调穿门序列。

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 1 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：响应独立评审（A）：在 verify_suraromu.py 中补齐 assert len(sols) == 1 硬断言，复跑确认 SL-1/SL-2 均严格返回 SOLUTIONS=1, EDGES=12。

## 权威参照（≥ 3 项）

- [Nikoli — Suraromu (Slalom) Official Rules](https://www.nikoli.co.jp/en/puzzles/slalom/)
- [Puzz.link — Slalom (Suraromu) Rule Reference](https://puzz.link/rules.html?slalom)
- [Grandmaster Puzzles — Slalom Logic Puzzle Guide](https://www.gmpuzzles.com/blog/)
