# Cissoid of Zahradnik 扎赫拉德尼克三次蔓叶线与有理参数化交互工作室

- **批次编号**：`20270102-gem-102z8`（`P02` / `gem102z8`）
- **项目目录**：`cissoid-zahradnik-cubic-studio--gem102z8--p02`
- **分类**：`A` — 视觉艺术与物理数学仿真
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：`V3`（已完成）
## 项目简介

交互式研究 Zahradnik 三次曲线（双节点/尖点/孤立点形态随参数 b 连续演化的有理三次蔓叶线），提供有理参数化采样、奇点分类、曲率与切线分析及 Simpson 数值求积（a=2, b=−1 时回路面积 = 0.333650）。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 1 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：根据独立评审（Reviewer-A）在 paramCurvature 中加入 dx² + dy² < 1e-18 奇点保护，消除尖点（b=0, t=0）处零除 NaN 风险。

## 运行与复验方式

```bash
在浏览器打开 index.html，测试 b=0 尖点奇点稳定性以及 a=2, b=-1 下的 Simpson 积分读数（0.333650）。
```

## 权威参照（References）

- [MathCurve — Cissoid of Zahradnik (Robert Ferréol)](https://mathcurve.com/courbes2d.gb/cissoide/cissoide.shtml)
- [Wolfram MathWorld — Cissoid](https://mathworld.wolfram.com/Cissoid.html)
- [Lockwood, E. H. (1961): A Book of Curves (Cambridge University Press)](https://www.cambridge.org/core/books/book-of-curves/)
