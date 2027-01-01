# 双支三次椭圆卵形线 (Bipartite Cubic Elliptic Oval) 曲率与闭合卵面积交互工作室

- **项目编号**：`bipartite-cubic-elliptic-oval-studio--gem93q8--p01`（批次 `20270101-gem-93q8` / 槽位 `P01`）
- **类别**：`A` — 代数曲线与经典几何交互可视化
- **入口文件**：`index.html`
- **独立评审数**：1 名独立只读子智能体评审
- **状态**：已完成（V3 复验通过）

## 项目简介

交互式渲染双支三次椭圆曲线 y² = x(x−a)(x−b) 的闭合卵支 [0,a] 与无穷分支 [b,∞)，实时计算判别式 Δ = a²b²(b−a)²、解析曲率 κ（x=0.66, a=1.2, b=2.6 时 κ=1.95945 vs 有限差分 1.95950）及去奇点三角换元 Simpson 卵面积（1.59487423 vs 中点法 1.59487971）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 1 名独立子智能体逐行代码与实验评审。
- **V3**：根据 Reviewer A 建议，在 b 参数下限钳位 (b ≥ a + 0.15) 时同步更新滑块 DOM 值 sb.value，避免 UI 滑块与数值读数失步。

## 真实权威参照

- [J. H. Silverman, The Arithmetic of Elliptic Curves (2nd ed., Springer GTM 106)](https://link.springer.com/book/10.1007/978-0-387-09494-6)
- [MacTutor History of Mathematics: Elliptic Curves / Bipartite Cubic](https://mathshistory.st-andrews.ac.uk/Curves/)
- [Wolfram MathWorld: Elliptic Curve](https://mathworld.wolfram.com/EllipticCurve.html)
