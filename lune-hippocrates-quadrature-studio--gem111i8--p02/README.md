# 希波克拉底月牙（Lune of Hippocrates）古希腊可求积定理交互工作室

- **项目 ID**: `lune-hippocrates-quadrature-studio--gem111i8--p02`
- **所属批次**: `20270102-gem-111i8`（槽位 `P02`，类别 `A · 解析几何与非线性动力学仿真`）
- **入口文件**: `index.html`
- **当前状态**: `已完成（V3）`｜**独立评审**: `1 名`

## 项目简介

可视化公元前 5 世纪希波克拉底月牙定理（以直角三角形两直角边为直径作半圆，减去斜边半圆后两月牙面积之和恒等于原直角三角形面积），提供边长比例/半径调节、面积分解动画与自适应缩放（V3 修复大尺寸视口溢出）。

## 运行方式

直接在现代浏览器中打开 `index.html` 即可交互运行（零外部构建依赖）。

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（A）给出 MINOR_FIX：指出大半径或极端直角边比例下月牙外弧可能触及画布边缘。
- **V3**: 按评审意见引入基于包络边界的自适应缩放系数 sc，确保所有合法直角三角形与月牙完整居中显示。

## 权威参照（≥ 3 条）

- [Dunham, W. (1990) — Journey through Genius: Hippocrates' Quadrature of the Lune (Ch. 1)](https://www.wiley.com/en-us/Journey+through+Genius-p-9780471500308)
- [Wolfram MathWorld — Lune of Hippocrates](https://mathworld.wolfram.com/Lune.html)
- [MacTutor History of Mathematics — Hippocrates of Chios](https://mathshistory.st-andrews.ac.uk/Biographies/Hippocrates/)
