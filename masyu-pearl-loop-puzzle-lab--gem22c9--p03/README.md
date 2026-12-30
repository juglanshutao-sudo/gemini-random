# Masyu（珍珠项链）唯一解单环逻辑谜题实验室

- **项目 ID**：`masyu-pearl-loop-puzzle-lab--gem22c9--p03`
- **所属批次**：`20261230-gem-22c9`（槽位 `P03`）
- **分类**：B — 逻辑谜题与约束求解
- **定位与评审**：标准独立研发项目（1 名独立评审）
- **入口文件**：`index.html`

## 项目简介

交互式 5×5 Masyu 黑白珍珠单环逻辑谜题实验室，内置 2 套经独立穷举求解器验证严格唯一解的关卡，支持实时单连通回路检测、白珍珠直穿转弯与黑珍珠拐弯长直臂规则校验。

## 运行与验证

在浏览器打开 `index.html` 即可交互解题。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1 使用独立边匹配 DFS 求解器穷举复验 2 套 5×5 盘面，确认均为严格唯一解（SOLUTIONS == 1）且与内置解答一致，Node.js 语法校验 PASS。
- **V3**：保持经双独立求解器确认唯一解的关卡与实时回路规则检验器，完成元数据与目录归档。

## 权威参照

- [Nikoli — Masyu Official Rules](https://www.nikoli.co.jp/en/puzzles/masyu/)
- [Wikipedia — Masyu](https://en.wikipedia.org/wiki/Masyu)
- [Grandmaster Puzzles — Masyu Rules & Techniques](https://www.gmpuzzles.com/blog/masyu-rules-and-info/)
