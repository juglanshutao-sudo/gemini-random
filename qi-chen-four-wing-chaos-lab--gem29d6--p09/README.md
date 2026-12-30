# Qi 三维非线性混沌吸引子与 Benettin Lyapunov 数值实验室

- **项目 ID**：`qi-chen-four-wing-chaos-lab--gem29d6--p09`
- **所属批次**：`20261230-gem-29d6`（槽位 `P09`）
- **类别**：`F` — 非线性动力系统与混沌吸引子数值实验室
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式 Qi 三维混沌吸引子实验室，采用 RK4 积分与全步瞬态 Benettin 切向量重正化算法实时渲染三维投影轨迹、计算最大李雅普诺夫指数 λ₁ 与精确常散度 ∇·F=-(a+1+b)，附 25 组二维滑块网格有界性验证脚本。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #3 PASS：ODE、RK4、常散度 -(a+1+b)、瞬态期 Benettin 重正化及 HTML/Python 一致性全部精确，25/25 网格有界（a=35, b=8 时 R_max=64.723, λ₁=1.9893）。

## 快速运行与复现

```bash
python3 verify_qi.py
```

## 权威参照（≥ 3 个）

- [Qi, G. et al. (2005). Analysis of a new chaotic system. Physica A, 352(2-4), 295-308.](https://doi.org/10.1016/j.physa.2004.12.040)
- [Benettin, G. et al. (1980). Lyapunov characteristic exponents for smooth dynamical systems. Meccanica, 15, 9-20.](https://doi.org/10.1007/BF02128236)
- [Sprott, J. C. — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/elegchaos.htm)
