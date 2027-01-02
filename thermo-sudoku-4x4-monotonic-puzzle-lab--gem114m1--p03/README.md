# 4×4 温度计单调数独（Thermo Sudoku）唯一解交互谜题实验室

- **项目 ID**: `thermo-sudoku-4x4-monotonic-puzzle-lab--gem114m1--p03`
- **所属批次**: `20270102-gem-114m1`（槽位 `P03`）
- **分类**: B. 逻辑谜题与组合约束游戏实验室
- **当前状态**: 已完成（`V3`，独立评审 1 份）

## 简介与核心验证

4×4 温度计单调数独交互谜题平台，内置 3 道经 Python 回溯求解器证明严格唯一解的关卡（含零线索纯温度计关卡），支持实时温度计路径单调递增校验、冲突高亮与键盘/点击输入保护。

## 运行与验证

在浏览器中打开 `index.html`

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 1 名独立只读子智能体评审。
- **V3**: 依据独立评审 #1 意见，在 keydown 事件监听器中补齐 givens 锁定守卫（禁止键盘覆写初始线索格），并通过 verify_thermo.py 复验全部 3 关严格唯一解。

## 权威参照

- [Cracking the Cryptic — Thermo Sudoku Rules & Variants Guide](https://www.youtube.com/@CrackingTheCryptic)
- [Logic Masters Deutschland — Thermo-Sudoku Variant Specification](https://logic-masters.de/Raetselportal/Suche/erweitert.php)
- [Wikipedia: Glossary of Sudoku (Thermometer Sudoku)](https://en.wikipedia.org/wiki/Glossary_of_Sudoku)
