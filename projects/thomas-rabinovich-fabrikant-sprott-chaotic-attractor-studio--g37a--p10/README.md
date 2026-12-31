# 奇异吸引子三维混沌工作室 (Thomas / Rabinovich-Fabrikant / Sprott-B / Dadras)

- **批次 / 槽位**: `20261231-g37a` / `P10`
- **类别**: `A`（探索研发：`False`，真实需求：`False`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `web/index.html`

## 项目简介
集 Python RK4 数值积分、Benettin 最大李雅普诺夫指数估计与 HTML5 Canvas 实时三维旋转投影于一体的混沌吸引子工作室，支持 Thomas、Rabinovich-Fabrikant、Sprott-B 与 Dadras 四类奇异吸引子。

## 核心机制与 V2 整改亮点
采用经典四阶龙格-库塔积分器与实时 3D 欧拉旋转/景深着色彩带渲染；V2 补充 steps<=0、dt<=0、非有限初值/参数与系统名校验，并在前端支持实时参数调节与视角交互。

## 参照项目与差距分析
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

**差距分析**：常规网页吸引子演示往往仅硬编码单一 Lorenz 方程且无李雅普诺夫指数定量计算；本工作室覆盖四类非线性动力学吸引子并配对 Python 精确积分与前端实时 3D 渲染。

## 独立对抗评审与复验
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **评审摘要**：R5 指出 integrate_trajectory 缺少 steps<=0、dt<=0 与 NaN/Inf 输入校验。V2 补齐全部边界校验并新增验证单元测试通过。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
