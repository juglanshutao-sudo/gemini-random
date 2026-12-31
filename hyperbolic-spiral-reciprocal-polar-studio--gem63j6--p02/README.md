# Hyperbolic Spiral 双曲倒数螺线极坐标与弧长工作室

- **项目 ID**：`hyperbolic-spiral-reciprocal-polar-studio--gem63j6--p02`
- **所属批次**：`20261231-gem-63j6`（槽位 `P02`）
- **类别**：A · 数学曲线、几何与物理动力交互工作室
- **入口文件**：`index.html`
- **独立评审人数**：1

## 项目简介

交互式双曲螺线 r(θ) = a/θ 极坐标几何工作室，实时呈现水平渐近线 y=a、闭式弧长原函数 F(θ)=a(arsinh(θ)−√(1+θ²)/θ) 与 Simpson 数值积分对拍、精确扫掠面积 0.5a²(1/θ₁−1/θ₂) 及解析曲率 κ(θ)=θ⁴/(a(1+θ²)^(3/2))。V3 修正解析曲率公式后与有限差分相对误差降至 1.70e-7。

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：独立评审员 A 评 REQUEST_CHANGES：精准捕获 index.html 中双曲螺线曲率公式遗漏一个 θ 因子（原写为 θ³/(a(1+θ²)^(3/2))，正确解析式应为 θ⁴/(a(1+θ²)^(3/2))）。
- **V3**：已将 index.html 公式文案与 curvatureExact() 修正为 θ⁴/(a(1+θ²)^(3/2))，并经 Node VM 多参数有限差分交叉核验（最大相对误差 1.702e-7）复验通过。

## 参考资料

- [Wolfram MathWorld — Hyperbolic Spiral](https://mathworld.wolfram.com/HyperbolicSpiral.html)
- [MacTutor History of Mathematics — Hyperbolic Spiral (Varignon 1704)](https://mathshistory.st-andrews.ac.uk/Curves/Hyperbolic/)
- [NIST Digital Library of Mathematical Functions (DLMF) — Inverse Hyperbolic Functions](https://dlmf.nist.gov/4.37)
