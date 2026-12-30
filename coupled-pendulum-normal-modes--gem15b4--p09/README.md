# Coupled Pendulums & Normal Modes Beat Physics Simulator

- **项目编号**：`coupled-pendulum-normal-modes--gem15b4--p09`（批次 `20261230-gem-15b4` / 槽位 `P09`）
- **分类**：D · 物理仿真与开发工作流
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介
Interactive RK4 physics simulator of two spring-coupled pendulums demonstrating symmetric mode ω₁ = √(g/L), antisymmetric mode ω₂ = √(g/L + 2k/m), energy-transfer beat period, real-time dual waveform plots, refresh-rate-independent substepping, and a standalone Python energy-conservation verifier.

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：Attached the visual coupling spring directly at full bob length (1.0L) to match deriv()/energy() (ω₂ = √(g/L + 2k/m)) and switched animation stepping to clamped performance.now() elapsed dt with RK4 substeps for refresh-rate-independent playback.

## 权威参考
- [Taylor, J. R. (2005) Classical Mechanics — Ch. 11 Coupled Oscillators and Normal Modes](https://uscibooks.aip.org/books/classical-mechanics/)
- [French, A. P. (1971) Vibrations and Waves — MIT Introductory Physics Series](https://en.wikipedia.org/wiki/Normal_mode)
- [Hairer, E., Nørsett, S. P. & Wanner, G. (1993) Solving Ordinary Differential Equations I (RK4)](https://doi.org/10.1007/978-3-540-78862-1)
