# 杀手数独 4×4 (Killer Sudoku) 虚线笼和逻辑谜题交互实验室

- **项目编号**：`killersudoku-4x4-cage-sum-puzzle-lab--gem91n6--p03`（批次 `20270101-gem-91n6` · 槽位 `P03`）
- **分类**：`B` — 交互式逻辑谜题与求解器实验室
- **迭代状态**：`V3` 已完成（独立评审数：`1`）

## 简介与核心结果

支持双关卡（KS-1 / KS-2）交互填数、实时笼和/行列宫冲突检测与唯一解展示；随附 Python 穷举验证器 verify_killersudoku.py 遍历全部 288 个合法 4×4 数独终盘，严格证实 KS-1 与 KS-2 均具备数学唯一解。

## 快速运行

- 入口文件：`index.html`
- 运行方式：在浏览器打开 `index.html`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 1 名独立只读子智能体执行代码与实验审查。
- **V3**：独立评审直接评定 PASS，无阻塞缺陷；V3 阶段复验全部 288 终盘枚举及两关卡唯一解通过。

## 权威参照（References）

- [Nikoli — Killer Sudoku (Samunamupure) Official Rules](https://www.nikoli.co.jp/en/puzzles/killer_sudoku/)
- [Wikipedia — Killer Sudoku](https://en.wikipedia.org/wiki/Killer_sudoku)
- [B. Felgenhauer & F. Jarvis, Mathematics of Sudoku I (2006)](https://www.afjarvis.org.uk/maths/felgenhauer_jarvis_spec1.pdf)
