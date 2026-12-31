# Booth's Lemniscate & Hippopede 布斯双纽线与马蹄曲线交互工作室

- **项目编号**：`booth-lemniscate-hippopede-studio--gem54z6--p01`
- **所属批次**：`20261231-gem-54z6`（槽位 `P01`）
- **分类**：A · 经典几何曲线与非线性混沌动力系统交互实验室
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`1`
- **入口文件**：`index.html`

## 项目简介

解析极坐标射流 rJet() 与辛普森积分/解析面积双校验的布斯双纽线交互工作室，覆盖椭圆凹腰（d<c/2）、凸卵（d≥c/2）与双曲双叶（d<0）全形态，面积相对误差 <1e-6，曲率差分验证 3.54e-7。

## 验证与复测结果

- Node VM 数值校验：4 种参数形态下 exactArea() 与 areaSimpson(N=800) 相对误差均 < 1e-6（最大绝对差 3.81e-13），极坐标解析曲率与 h=1e-5 中心差分误差 3.54e-7。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 1 名独立只读评审员进行源码、边界与统计审计。
- **V3**：采纳独立评审员 A 意见：将凹腰/凸卵形态判据修正为精确解析拐点阈值 d < c/2（原为 d < c），并将副标题原始 LaTeX 符号替换为浏览器原生可读 Unicode 数学表达式。

## 权威参照

- [MacTutor History of Mathematics — Hippopede (Booth's Lemniscate)](https://mathshistory.st-andrews.ac.uk/Curves/Hippopede/)
- [Wolfram MathWorld — Hippopede](https://mathworld.wolfram.com/Hippopede.html)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover](https://archive.org/details/catalogofspecial0000lawr)
