# Newton's Trident (牛顿三叉戟三次曲线) 交互几何工作室

- **批次 / 槽位**：`20261231-gem-72u6` / `P01`
- **分类**：A · 数学几何可视化、动力系统与混沌实验室
- **状态**：已完成（`V3`）
- **独立评审数**：1 名
- **入口文件**：`index.html`

## 项目简介

牛顿 1701 年经典三次平面曲线 xy = cx³ + dx² + ex + f 交互几何实验室，支持四参数实时调控、垂直渐近线 x=0 与抛物渐近分支 y=cx²+dx+e 可视化、解析曲率 κ 与中心差分数值校验（实测最大相对误差 4.72e-07）。

## 实测验证结果

解析曲率与中心差分数值验证误差 4.72e-07；双分支与渐近线渲染正常。

## 独立评审与 V3 修复记录

- **V2 独立评审**：独立评审员 A 评 PASS（通过）：确认三次曲线分支绘制、抛物渐近线与解析曲率公式（误差 4.72e-07）均正确且无数值奇点崩溃。
- **V3 修复与复验**：保留 V1 稳定核心，完成元数据、README 与目录归档复核。

## 参考资料

- [MacTutor History of Mathematics — Trident of Newton](https://mathshistory.st-andrews.ac.uk/Curves/Trident/)
- [Wolfram MathWorld — Trident of Newton](https://mathworld.wolfram.com/TridentofNewton.html)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover](https://store.doverpublications.com/products/9780486602882)
