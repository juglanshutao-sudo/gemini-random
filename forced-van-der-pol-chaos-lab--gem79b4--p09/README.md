# Forced Van der Pol (1927) 受迫非线性振子混沌与 Lyapunov 实验室

- **项目编号**: `forced-van-der-pol-chaos-lab--gem79b4--p09`
- **所属批次**: `20270101-gem-79b4` (`P09`, 类别 `D`)
- **探索研发**: 否 | **真实需求证据**: 否 | **独立评审数**: 1

## 项目简介
受迫 Van der Pol 非自治动力学系统 x'=y, y'=μ(1−x²)y−x+A·sin(ωt) 交互相平面实验室与 Python RK4/Benettin 最大 Lyapunov 指数验证器，完整区分 Shaw 混沌区 (λ₁≈+0.093) 与锁相周期窗 (λ₁≈−0.048)。

## 验证与运行方式
- 入口文件: `index.html / verify_vdp.py`
- 验证命令: `python3 verify_vdp.py & Node.js VM 校验`

## V2 独立评审与 V3 修复复验
Reviewer-A 审阅结论 PASS_WITH_FIX → V3 已将前端 index.html 与 verify_vdp.py 完全统一为 A·sin(ωt) 驱动项、dt=0.005 及相同预设参数。

## 权威参照
- [Scholarpedia — Van der Pol Oscillator](http://www.scholarpedia.org/article/Van_der_Pol_oscillator)
- [Parlitz & Lauterborn (1987) — Period-doubling cascades and devil's staircases of the driven van der Pol oscillator](https://journals.aps.org/pra/abstract/10.1103/PhysRevA.36.1428)
- [Strogatz — Nonlinear Dynamics and Chaos (Van der Pol & Forced Oscillators)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
