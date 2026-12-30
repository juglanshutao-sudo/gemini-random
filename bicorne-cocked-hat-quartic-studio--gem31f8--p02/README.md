# 双角帽四次曲线（Bicorne / Cocked Hat）双尖点与参数化解析面积实验室

- **项目编号**：`bicorne-cocked-hat-quartic-studio--gem31f8--p02`（Batch `20261230-gem-31f8` / `P02`）
- **类别**：`A` — 交互式数学几何与物理视觉实验室
- **状态**：`已完成 (V3)` | **入口**：`index.html`
- **独立评审**：1 名只读独立子智能体评审

## 简介
Sylvester (1864) 双角帽四次曲线 y^2(a^2-x^2)=(x^2+2ay-a^2)^2 交互实验室，完整呈现隐式方程残差校验、参数化方程、双尖点 (±a, 0)、双顶点 (0, a) 与 (0, a/3) 及闭合解析面积 vs Simpson 积分（误差 1.42e-14）。

## 真实验证记录
- `Node vm.Script OK; implicit/parametric residual < 1e-12; area diff = 1.42e-14`

## V0–V3 迭代日志
- V0: 推导双角帽四次曲线隐式与参数方程及闭合区域解析面积。
- V1: 完成 Canvas 渲染与实时隐式残差校验，通过 Node vm.Script 语法校验。
- V2: 独立评审员 #1 验证隐式/参数残差 < 1e-12、面积精度 1.42e-14，指出遗留草稿注释与固定画布高度。
- V3: 清理 exactArea 遗留草稿注释并升级响应式 aspect-ratio CSS，复验 Node 语法通过。

## 权威参照
- J. J. Sylvester, On the Real and Imaginary Roots of Algebraical Equations, Phil. Trans. R. Soc. (1864)
- Wolfram MathWorld: Bicorne (https://mathworld.wolfram.com/Bicorne.html)
- MacTutor History of Mathematics: Bicorne Curve
