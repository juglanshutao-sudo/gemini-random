# 4×4 箭头求和数独（Arrow Sudoku）唯一解交互谜题实验室

- **项目 ID**: `arrow-sudoku-4x4-sum-puzzle-lab--gem114m1--p04`
- **所属批次**: `20270102-gem-114m1`（槽位 `P04`）
- **分类**: B. 逻辑谜题与组合约束游戏实验室
- **当前状态**: 已完成（`V3`，独立评审 1 份）

## 简介与核心验证

4×4 箭头求和数独交互谜题实验室，每条箭头圆圈格数值须等于箭身各格之和；内置 3 道经 verify_arrow.py 穷举验证严格唯一解的关卡，支持 SVG 箭头路径高亮与实时求和冲突检测。

## 运行与验证

在浏览器中打开 `index.html`

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 1 名独立只读子智能体评审。
- **V3**: 独立评审 #1 核验 3 道关卡唯一解、SVG 箭头渲染与键盘/点击锁定均无缺陷（PASS），verify_arrow.py 复验 ALL_ARROW_OK。

## 权威参照

- [World Puzzle Federation — Arrow Sudoku Standard Rules](https://www.worldpuzzle.org/)
- [GMPuzzles — Arrow Sudoku Rules & Examples](https://www.gmpuzzles.com/blog/arrow-sudoku-rules-and-info/)
- [Wikipedia: Sudoku Variants](https://en.wikipedia.org/wiki/Sudoku#Variants)
