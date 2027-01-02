# 最速降线摆线竞速物理工作室 (Cycloid Brachistochrone Studio)

- **批次与槽位**：`20270101-g44e` / `P12`（分类 `A`）
- **入口文件**：`web/index.html`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查状态**：`blocked_by_sandbox_chromium_zygote`

## 项目概述

基于二分法精确求解两点间最速降线摆线参数 $(\theta_1, R)$，在 HTML5 Canvas 上实时模拟质点沿摆线、抛物线与直线三条光滑轨道的重力下滑竞速与等时性（Tautochrone）物理验证。

## 核心机制与 V2 整改亮点

V2 修复宽长比 `dx/dy` 较大时摆线最低点越过终点高度 `dy` 导致 Canvas 纵向裁切的问题（R5 P1），动态按曲线真实 `maxY` 缩放视口并保持等比例坐标，确保摆线下凹弧段完整可见。

## 实测结论与关键能力

- **物理验证**：任意 $(dx, dy) > 0$ 下，摆线严格取得最短下滑时间 $T_{\text{cycloid}} = \theta_1 \sqrt{R / g} < T_{\text{parabola}} < T_{\text{line}}$，且同一摆线任意起点释放到达最低点耗时恒定。
- **环境说明**：沙箱内无头 Chromium 受 zygote 权限限制（`blocked_by_sandbox_chromium_zygote`），前端经 `node --check web/app.js` 校验，物理求解器经 `unittest` 全量通过。

## 真实参照项目与差距分析

- **[SciPy `optimize.brentq`](https://github.com/scipy/scipy)**：工业级一维求根库；本项目内置零依赖高精度二分法求解 $(\theta - \sin\theta)/(1 - \cos\theta) = \Delta x / \Delta y$。
- **[SymPy `physics.mechanics`](https://github.com/sympy/sympy)**：偏重符号拉格朗日推导；本项目补齐实时可调终点的三轨道竞速动画与精确下滑时间比对。
- **[Interactive Physics Canvas Demos](https://github.com/pmiloslavsky/strange_attractor_visualizer)**：提供 Canvas 渲染范式；本项目修复高 `dx/dy` 摆线下凹弧段视口自适应防裁切。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
