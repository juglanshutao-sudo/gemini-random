# 扎斯拉夫斯基 (Zaslavskii 1978) 二维耗散混沌映射交互实验室

- **项目编号**：`zaslavskii-1978-dissipative-chaos-map-lab--gem86i1--p14`（批次 `20270101-gem-86i1` / 槽位 `P14`）
- **分类**：A · 交互几何与数学可视化实验室
- **状态**：已完成（V3）｜独立评审数：1
- **入口文件**：`index.html`

## 简介
实现 Zaslavskii (1978) 周期脉冲阻尼振子二维耗散混沌映射的交互相图可视化与解析雅可比 Benettin 最大李雅普诺夫指数验证器（ε=0.30 时 λ₁=+3.68194，且逐步断言精确面积收缩率 det(J)=exp(-3)）。

## V0–V3 迭代摘要
- **V0**：与历史 1,360 项零重叠查重并完成 `lab/coordination` 登记。
- **V1**：核心代码落地与自动化自测/基准验证通过。
- **V2**：完成 1 名独立只读评审。
- **V3**：根据独立评审在 verify_zaslavskii.py 中新增逐步解析雅可比行列式断言 |det(J) - exp(-r)| < 1e-12 及切向量范数除零保护，并复验通过。

## 权威参照（≥ 3 项）
- [Zaslavskii, G. M. (1978) — The simplest case of a strange attractor, Physics Letters A 69(3): 145–147](https://doi.org/10.1016/0375-9601(78)90195-0)
- [Sprott, J. C. (2003) — Chaos and Time-Series Analysis, Oxford University Press](https://sprott.physics.wisc.edu/chaos/)
- [Wikipedia — Zaslavskii Map](https://en.wikipedia.org/wiki/Zaslavskii_map)
