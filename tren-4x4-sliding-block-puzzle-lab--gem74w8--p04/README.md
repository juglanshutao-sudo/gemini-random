# P04 · Tren 4×4 滑块轨距逻辑谜题实验室（唯一解验证）

- **项目 ID**：`tren-4x4-sliding-block-puzzle-lab--gem74w8--p04`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：B · 组合逻辑谜题与唯一解求解器实验室
- **状态**：已完成（V3）
- **独立评审人数**：1 名
- **入口文件**：`index.html`
## 项目简介

4×4 棋盘 Tren 滑块逻辑谜题交互实验室，每辆 1×2/2×1 列车必须沿自身轴向无碰撞覆盖恰好对应数字的自由滑动步数；配套 verify_tren.py 回溯证明 TR-1、TR-2 关卡均具备严格唯一解。

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：独立评审员 A 评 PASS（通过）：复运行 verify_tren.py 确认 TR-1、TR-2 均唯一可解且滑块方向、滑动自由度约束校验无误。
4. **V3（修复与复验）**：保留已通过数学唯一性校验的核心实现，完善元数据与使用文档。

## 运行方式

在浏览器打开 `index.html` 交互放置/校验滑块；运行 `python3 verify_tren.py` 验证唯一解。

## 权威参考资料

- [GMPuzzles — Tren Rules & Logic Puzzles](https://www.gmpuzzles.com/blog/tren-rules-and-info/)
- [Logic Masters Deutschland — Tren Puzzle Archive](https://logic-masters.de/Raetselportal/Suche/erweitert.php?tag=Tren)
- [Wikipedia — Logic puzzle & Exact Cover Backtracking](https://en.wikipedia.org/wiki/Exact_cover)
