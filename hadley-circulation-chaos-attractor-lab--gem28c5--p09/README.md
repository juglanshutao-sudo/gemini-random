# Hadley 大气环流三维混沌吸引子与 Benettin Lyapunov 数值实验室

- **项目 ID**：`hadley-circulation-chaos-attractor-lab--gem28c5--p09`
- **所属批次**：`20261230-gem-28c5`（槽位 `P09`）
- **类别**：`F` — 非线性动力系统与混沌吸引子数值实验室
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式 Lorenz (1984) Hadley 大气环流三维非线性混沌系统实验室，采用四阶龙格-库塔（RK4）积分与 Benettin 切向量重正化算法实时计算最大李雅普诺夫指数 λ₁ 及相空间散度，并附 25 组二维滑块网格有界性验证脚本。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #3 MINOR 已全量修复并复验：在瞬态期（i<1500）同步执行 Benettin 切向量重正化消除 +0.0554 偏差，修正后经典参数 (a=0.25, F=8.00) 下 R_max=2.759, λ₁=0.1068，25/25 网格全部有界。

## 快速运行与复现

```bash
python3 verify_hadley.py
```

## 权威参照（≥ 3 个）

- [Lorenz, E. N. (1984). Irregularity: a fundamental property of the atmosphere. Tellus A, 36(2), 98-110.](https://doi.org/10.3402/tellusa.v36i2.11473)
- [Sprott, J. C. — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/elegchaos.htm)
- [Benettin, G. et al. (1980). Lyapunov characteristic exponents for smooth dynamical systems. Meccanica, 15, 9-20.](https://doi.org/10.1007/BF02128236)
