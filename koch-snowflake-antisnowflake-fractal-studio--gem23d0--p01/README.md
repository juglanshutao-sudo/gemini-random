# Koch 雪花与反雪花分形周长发散/面积收敛工作室 (`P01`)

- **批次**：`20261230-gem-23d0` · **类别**：`A` (分形几何与交互可视化) · **入口**：`index.html`
- **独立评审数**：1 · **状态**：已完成 (`V3`)

## 简介

交互式 Koch 雪花（外凸 A∞=8/5 A₀）、反雪花（内凹 A∞=2/5 A₀）与双叠加分形工作室，支持 0–6 阶迭代、拖拽平移与缩放，实时比对数值周长/面积与解析公式及 Hausdorff 维数 ln(4)/ln(3)≈1.261860。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：独立评审 #1 实测验证 n=0..6 外凸与内凹绕向、周长比误差 ≤8.57e-13、面积解析误差 ≤8.66e-15，Node.js 语法校验 PASS。
- **V3 修复与复验**：保持经独立评审验证的双模式几何与精确统计面板，完成元数据与目录归档。

## 权威参照

- [Helge von Koch (1904) — Sur une courbe continue sans tangente](https://en.wikipedia.org/wiki/Koch_snowflake)
- [Wolfram MathWorld — Koch Snowflake & Antisnowflake](https://mathworld.wolfram.com/KochSnowflake.html)
- [Benoit B. Mandelbrot (1982) — The Fractal Geometry of Nature](https://en.wikipedia.org/wiki/The_Fractal_Geometry_of_Nature)
