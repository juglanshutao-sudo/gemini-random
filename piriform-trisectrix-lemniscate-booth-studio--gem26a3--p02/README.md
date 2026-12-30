# 梨形曲线、麦克劳林三等分线与布斯双纽线几何工作室

- **项目 ID**：`piriform-trisectrix-lemniscate-booth-studio--gem26a3--p02`
- **所属批次**：`20261230-gem-26a3`（槽位 `P02`）
- **类别**：`A` — 交互式数学/几何/物理可视化
- **状态**：`已完成 (V3)`
- **独立评审人数**：`1`
- **主入口**：`index.html`

## 简介

交互式对比梨形曲线（面积 πab）、麦克劳林三等分线（闭合环面积 3√3a²）与布斯双纽线（面积 π(a+b)/2），内置解析面积与复合辛普森数值求积实时比对（误差 <= 5.44e-9）。

## V2 独立评审与 V3 修复复验

独立评审 #1 PASS：三条曲线参数方程、极角边界与精确面积公式均与复合辛普森数值积分吻合至 5.44e-9 以内，通过 node --check。

## 权威参考资料

- [Piriform curve — Wolfram MathWorld](https://mathworld.wolfram.com/PiriformCurve.html)
- [Trisectrix of Maclaurin — MacTutor History of Mathematics](https://mathshistory.st-andrews.ac.uk/Curves/Trisectrix/)
- [Lemniscate of Booth — Wikipedia](https://en.wikipedia.org/wiki/Lemniscate_of_Booth)
