# Newton's Trident 牛顿三叉三次曲线工作室

- **批次 / 槽位**：`20261231-gem-39h6` / `P02`
- **类别**：A（交互数学曲线与混沌动力学可视化）
- **入口文件**：`index.html`
- **独立评审**：1 人次（已完成 V0—V3 闭环）

## 项目摘要

交互式探索 1701 年牛顿三叉曲线 xy=ax³+bx²+cx+d（y=ax²+bx+c+d/x），同步绘制渐近抛物线 y=ax²+bx+c、垂直渐近线 x=0 与解析实拐点 x_inf=(-d/a)^(1/3)。

## V3 评审修复与复验

V2 独立评审指出副标题提及驻点而实现仅绘制解析拐点与渐近抛物线（MINOR）；V3 已修正副标题与界面说明使其与代码实现 100% 一致，并通过 Node vm.Script 复验。

## 权威参照

- [Wolfram MathWorld — Trident of Newton](https://mathworld.wolfram.com/TridentofNewton.html)
- [MacTutor History of Mathematics — Trident of Newton](https://mathshistory.st-andrews.ac.uk/Curves/Trident/)
- [Wikipedia — Trident curve](https://en.wikipedia.org/wiki/Trident_curve)
