# 超椭圆与拉梅曲线面积曲率交互工作室 (Superellipse & Lamé Curve Studio)

- **批次与槽位**：`20270101-g44e` / `P10`（分类 `A`）
- **入口文件**：`web/index.html`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查状态**：`blocked_by_sandbox_chromium_zygote`

## 项目概述

结合高精度对数伽马解析面积求解 Python 内核与 HTML5 Canvas 交互画板，实时探索超椭圆/拉梅曲线 $|x/a|^n + |y/b|^n = 1$ 从星形线（$n=0.5$）、菱形（$n=1$）、椭圆（$n=2$）到 iOS 方圆形（$n=4$）的几何形态、解析面积与鞋带数值面积误差、弧长及曲率极值。

## 核心机制与 V2 整改亮点

V2 修复极小指数 `n` 下 `math.lgamma(1 + 1/n)` 溢出风险（改用 `lgamma` 对数空间差分防溢出，R5 P2）并补齐边界单测；前端通过 `node --check web/app.js` 语法校验，无外部依赖。

## 实测结论与关键能力

- **解析 vs 数值验证**：对任意 $a, b, n > 0$，精确解析面积 $A = 4ab \frac{\Gamma(1 + 1/n)^2}{\Gamma(1 + 2/n)}$ 在对数域安全求值，并与多边形鞋带公式交叉校验。
- **环境说明**：沙箱内无头 Chromium 受 zygote 权限限制（`blocked_by_sandbox_chromium_zygote`），前端逻辑经 `node --check web/app.js` 校验，数值内核经 `unittest` 全量通过。

## 真实参照项目与差距分析

- **[SciPy `special.gammaln`](https://github.com/scipy/scipy)**：提供科学计算级伽马函数；本项目仅用标准库 `math.lgamma` 在对数域安全求值，避免小 `n` 溢出。
- **[NumPy](https://github.com/numpy/numpy)**：数值积分生态；本项目内置鞋带面积与离散曲率求解并与解析解实时比对。
- **[Interactive Geometry Canvas Visualizers](https://github.com/pmiloslavsky/strange_attractor_visualizer)**：提供参数曲线交互渲染思路；本项目补齐超椭圆解析公式与曲率热力叠加展示。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
