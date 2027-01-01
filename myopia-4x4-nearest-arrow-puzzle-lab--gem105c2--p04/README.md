# Myopia 4×4 最近黑格方向箭头逻辑谜题与连通性验证实验室

- **项目编号**: `myopia-4x4-nearest-arrow-puzzle-lab--gem105c2--p04`
- **批次**: `20270102-gem-105c2`（槽位 `P04`）
- **分类**: B · 交互逻辑谜题与唯一解验证
- **入口文件**: `index.html`
- **当前阶段**: V3（已完成，独立评审 1 名）

## 项目简介

交互式 4×4 Myopia 逻辑谜题实验室，结合四向最近黑格距离判定与 BFS 白格四连通约束；verify_myopia.py 经 2^16 穷举验证 MYOPIA-1 与 MYOPIA-2 均满足唯一解与白格单连通。

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 A（PASS）：verify_myopia.py 2^16 穷举确认 MYOPIA-1/MYOPIA-2 唯一解，BFS 4-连通性与前端 MyopiaEngine.whitesConnected 一致且 DOM 安全。
4. **V3**: 评审通过，复跑 verify_myopia.py 全部通过。

## 权威参照（≥ 3 项）

- [Grandmaster Puzzles — Myopia Logic Puzzle Rules](https://www.gmpuzzles.com/blog/myopia-rules-and-info/)
- [Logic Masters Deutschland — Myopia Variants](https://logic-masters.de/Raetselportal/Suche/erweitert.php?tag=Myopia)
- [Wikipedia — Grid-based Logic Puzzles & Connectivity Constraints](https://en.wikipedia.org/wiki/Logic_puzzle)
