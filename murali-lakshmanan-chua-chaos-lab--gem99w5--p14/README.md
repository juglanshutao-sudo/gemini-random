# Murali-Lakshmanan-Chua (MLC) 非自治驱动混沌电路相平面与 Poincaré 实验室

- **项目 ID**：`murali-lakshmanan-chua-chaos-lab--gem99w5--p14`
- **批次 / 槽位**：`20270102-gem-99w5` / `P14`
- **类别**：A（数学几何与动力学可视化）
- **入口文件**：`index.html`
- **配额属性**：探索研发=否 · 真实需求证据=否 · 独立评审=1 人次
- **当前状态**：`已完成 (V3)`

## 简介

交互式 MLC 最小非自治驱动混沌电路相空间与频闪 Poincaré 截面实验室，配套 Python 独立验证器确认 f=0.10/0.13/0.15 下最大 Lyapunov 指数均为正（+0.04911 至 +0.07928）。

## V3 评审修复与验证记录

独立评审 Reviewer-A 判定 PASS；`verify_mlc.py` 复验三组驱动幅值（f=0.10/0.13/0.15）均输出正 λ₁（+0.04911/+0.07808/+0.07928）且有界。

## 真实权威参照

- [Murali, Lakshmanan & Chua (1994): The Simplest Dissipative Nonautonomous Chaotic Circuit (IEEE TCAS-I)](https://doi.org/10.1109/81.295246)
- [Lakshmanan & Murali (1996): Chaos in Nonlinear Oscillators — Controlling and Synchronization](https://doi.org/10.1142/2637)
- [Strogatz (2015): Nonlinear Dynamics and Chaos (2nd ed.)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos)
