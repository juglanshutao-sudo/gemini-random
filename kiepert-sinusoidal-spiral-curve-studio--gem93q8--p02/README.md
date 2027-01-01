# 基佩特正弦螺线 (Kiepert Curve, r³ = a³ cos 3θ) 极坐标曲率与叶面积交互工作室

- **项目编号**：`kiepert-sinusoidal-spiral-curve-studio--gem93q8--p02`（批次 `20270101-gem-93q8` / 槽位 `P02`）
- **类别**：`A` — 代数曲线与经典几何交互可视化
- **入口文件**：`index.html`
- **独立评审数**：1 名独立只读子智能体评审
- **状态**：已完成（V3 复验通过）

## 项目简介

交互式探索 n=3 正弦螺线（基佩特曲线 r³ = a³ cos 3θ）的三叶极坐标几何、隐式六次方程验证、解析曲率（a=1.5, θ=12° 时 κ=2.31529941）及去奇点换元 Simpson 叶面积（2.5205654257，与解析 Beta 函数相对误差 2.00e-12）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 1 名独立子智能体逐行代码与实验评审。
- **V3**：根据 Reviewer A 建议，修正代码注释中正弦螺线通用曲率公式为精确形式 κ = ((n+1)/a)·cos^((n−1)/n)(nθ)。

## 真实权威参照

- [MacTutor History of Mathematics: Sinusoidal Spirals](https://mathshistory.st-andrews.ac.uk/Curves/Sinusoidal/)
- [Wolfram MathWorld: Sinusoidal Spiral](https://mathworld.wolfram.com/SinusoidalSpiral.html)
- [J. D. Lawrence, A Catalog of Special Plane Curves (Dover, 1972)](https://store.doverpublications.com/0486602885.html)
