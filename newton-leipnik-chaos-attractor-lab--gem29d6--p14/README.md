# Newton-Leipnik 双共存奇异混沌吸引子与 Lyapunov 数值实验室

- **项目 ID**：`newton-leipnik-chaos-attractor-lab--gem29d6--p14`
- **所属批次**：`20261230-gem-29d6`（槽位 `P14`）
- **类别**：`F` — 非线性动力系统与混沌吸引子数值实验室
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式 Newton–Leipnik (1981) 三维双共存奇异吸引子数值实验室，采用 RK4 积分与全步瞬态 Benettin 切向量重正化算法实时计算最大 Lyapunov 指数 λ₁ 与精确常散度 ∇·F=-a-0.4+b，附 25 组二维滑块网格有界性验证脚本。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #3 PASS：Newton-Leipnik 方程、RK4、常散度 -a-0.4+b、瞬态重正化及 HTML/Python 参数网格完全一致，25/25 网格有界（a=0.40, b=0.175 时 R_max=0.9184, λ₁=0.0572）。

## 快速运行与复现

```bash
python3 verify_newton_leipnik.py
```

## 权威参照（≥ 3 个）

- [Leipnik, R. B. & Newton, T. A. (1981). Double strange attractors in rigid body motion with linear feedback control. Physics Letters A, 86(2), 63-67.](https://doi.org/10.1016/0375-9601(81)90165-1)
- [Sprott, J. C. — Chaos and Time-Series Analysis (Oxford University Press)](https://sprott.physics.wisc.edu/chaos/)
- [Lyapunov exponent — Wikipedia](https://en.wikipedia.org/wiki/Lyapunov_exponent)
