# 扭曲爱德华兹椭圆曲线 (Twisted Edwards Curve) 群律与完备加法交互工作室

- **项目编号**：`edwards-twisted-elliptic-curve-studio--gem92p7--p01`
- **批次号**：`20270101-gem-92p7`（槽位 `P01`）
- **分类**：A — 数学/几何/物理交互工作室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目概述与实测结果

交互式探索扭曲爱德华兹曲线 ax² + y² = 1 + dx²y²（含 Ed25519 同源曲线族），可视化完备加法公式（无无穷远点例外）、点倍加与实平面隐式残差实时核验。

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 1 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：独立子智能体评审一次性 PASS；核验扭曲爱德华兹完备加法公式、参数滑块边界及画布自适应缩放均通过。

## 真实权威参照

- [D. J. Bernstein et al., Twisted Edwards Curves (AFRICACRYPT 2008)](https://eprint.iacr.org/2008/013)
- [H. M. Edwards, A Normal Form for Elliptic Curves (Bull. AMS, 2007)](https://www.ams.org/journals/bull/2007-44-03/S0273-0979-07-01153-6/)
- [RFC 8032 — Edwards-Curve Digital Signature Algorithm (EdDSA)](https://datatracker.ietf.org/doc/html/rfc8032)
