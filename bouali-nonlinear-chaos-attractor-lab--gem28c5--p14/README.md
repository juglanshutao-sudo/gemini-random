# Bouali 三维非线性混沌吸引子与 Lyapunov 指数数值实验室

- **项目 ID**：`bouali-nonlinear-chaos-attractor-lab--gem28c5--p14`
- **所属批次**：`20261230-gem-28c5`（槽位 `P14`）
- **类别**：`F` — 非线性动力系统与混沌吸引子数值实验室
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式 Bouali (2012) 三维非线性混沌系统实验室，采用 RK4 积分与 Benettin 切向量重正化实时渲染奇异吸引子双翼轨迹、计算最大 Lyapunov 指数 λ₁ 并展示解析散度公式 ∇·F = x²+sx-y+2.95，附 25 组参数网格有界性验证脚本。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #3 MINOR 已全量修复并复验：在瞬态期（i<1500）同步执行 Benettin 重正化消除 -0.0261 偏差，并补充显示解析散度公式；修正后默认参数 (α=0.30, s=1.00) 下 R_max=11.912, λ₁=0.2538，25/25 网格全部有界。

## 快速运行与复现

```bash
python3 verify_bouali.py
```

## 权威参照（≥ 3 个）

- [Bouali, S. et al. (2012). A 3D strange attractor with a distinctive silhouette: the butterfly effect revisited. Nonlinear Dynamics, 68, 567-576.](https://doi.org/10.1007/s11071-011-0238-5)
- [Sprott, J. C. — Chaos and Time-Series Analysis (Oxford University Press)](https://sprott.physics.wisc.edu/chaos/)
- [Lyapunov exponent — Wikipedia](https://en.wikipedia.org/wiki/Lyapunov_exponent)
