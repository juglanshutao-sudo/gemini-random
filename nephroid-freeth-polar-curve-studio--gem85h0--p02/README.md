# 弗里斯肾形线 (Freeth's Nephroid) 极坐标交互工作室

- **项目编号**：`P02` / `nephroid-freeth-polar-curve-studio--gem85h0--p02`
- **所属批次**：`20270101-gem-85h0`（独立工作分支 `batch/20270101-gem-85h0`）
- **类别**：`A`（交互数学/逻辑/数据结构作品）
- **入口文件**：`index.html`
- **独立评审数**：1

## 简介

纯前端交互式 Freeth's Nephroid 极坐标曲线 r(θ)=a(1+2sin(θ/2)), θ∈[0,4π] 工作室，内置自适应画布缩放、解析极坐标曲率与有限差分对比、以及 4π 完整双周期扫掠面积 6πa² 的 Simpson 数值核验。

## 迭代与复验记录（V0–V3）

- **V0**：完成立项登记、历史零重叠查重与最小原型骨架。
- **V1**：实现完整功能并执行自动化自测 / 12 种子可复现实验。
- **V2**：完成 1 名独立评审审查并定位边界缺陷。
- **V3**：采纳 Reviewer-A 意见，将固定 scale=75 改为自适应 scale=min(W,H)*0.44/(3a) 消除 a=1.4/1.6 画布裁切，并在 numericCurvature 增加 den<1e-12 防除零保护，Node VM 实测边界 [0,660]×[0,520] 无越界。

## 权威参照

- [MacTutor History of Mathematics — Freeth's Nephroid](https://mathshistory.st-andrews.ac.uk/Curves/Freeths/)
- [MathWorld — Freeth's Nephroid](https://mathworld.wolfram.com/FreethsNephroid.html)
- [2D Curves (Robert Ferréol) — Freeth's Nephroid](https://mathcurve.com/courbes2d.gb/nephroidedefreeth/nephroidedefreeth.shtml)
