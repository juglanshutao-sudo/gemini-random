# P04 — Yajisan-Kazusan 箭头真假提示逻辑谜题与唯一解验证实验室

- **项目 ID**：`yajisan-kazusan-arrow-puzzle-lab--gem33b2--p04`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`B`（逻辑谜题求解与唯一解验证）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

实现 Nikoli 风格 Yajisan-Kazusan 逻辑谜题交互实验室与 verify_yajisan.py 精确验证器：黑格互不相邻、白格全局四连通、所有未涂黑提示格的箭头方向黑格计数必须严格为真，两套 4×4 关卡均通过 SOLUTIONS=1 唯一解穷举验证。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #1 核验黑格非邻接约束、白格单连通性及真提示箭头计数逻辑，两套关卡 SOLUTIONS=1 校验无误。
- **V3**：复验 verify_yajisan.py 唯一解输出与前端 Node vm.Script 语法全部通过。

## 权威参照

- [Nikoli — Yajisan-Kazusan Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/yajisan_kazusan/)
- [Puzz.link — Yajisan-Kazusan Rules](https://puzz.link/rules.html?yajikazu)
- [Grandmaster Puzzles — Yajisan-Kazusan](https://www.gmpuzzles.com/blog/category/shading/yajisan-kazusan/)
