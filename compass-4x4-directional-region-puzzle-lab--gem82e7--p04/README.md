# Compass 4×4 方向连通分区逻辑谜题实验室

- **项目编号**：`compass-4x4-directional-region-puzzle-lab--gem82e7--p04`
- **所属批次**：`20270101-gem-82e7`（槽位 `P04`，类别 `B`）
- **入口文件**：`index.html / verify_compass.py`
- **独立评审人数**：1

## 简介

4×4 Compass 方向分区谜题交互界面与 Python 回溯唯一解验证器：每个罗盘格向正交四邻连通扩张，严格满足北/南/东/西四向相对格数约束，内置两道经全空间回溯证明唯一解（unique=1）的关卡。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-A 独立复跑 verify_compass.py 确认 P04-1 与 P04-2 四连通性及四向格数约束满足唯一解（unique=1），判定 PASS。

## 参考资料

- [Grandmaster Puzzles — Compass Puzzle Rules](https://www.gmpuzzles.com/blog/compass-rules-and-info/)
- [Nikoli / Logic Masters Deutschland — Compass Variants](https://logic-masters.de/Raetselportal/Suche/erweitert.php)
- [Wikipedia — Exact Cover & Backtracking Solvers](https://en.wikipedia.org/wiki/Exact_cover)
