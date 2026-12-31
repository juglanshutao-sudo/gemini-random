# 威佐夫博弈与 Sprague-Grundy 黄金分割交互工作室 (Wythoff Nim Studio)

- **批次与槽位**：`20270101-g44e` / `P11`（分类 `B`）
- **入口文件**：`web/index.html`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查状态**：`blocked_by_sandbox_chromium_zygote`

## 项目概述

结合精确整数 Beatty 序列（纯 `math.isqrt` 无浮点误差）与二维 Sprague-Grundy mex 动态规划内核，打造可人机对弈、热力图浏览冷态（P-positions）与最佳制胜步推导的 HTML5 Canvas 组合博弈工作室。

## 核心机制与 V2 整改亮点

V2 将黄金分割 Beatty 序列从 IEEE-754 浮点乘法升级为精确大整数 `math.isqrt(5 * k * k)` 计算（R5 P2），彻底消除大堆数下的舍入漂移，并与二维 Sprague-Grundy DP 矩阵逐格交叉验证零误差。

## 实测结论与关键能力

- **精确整数 Beatty 序列**：$a_k = \lfloor k \phi \rfloor = (k + \lfloor \sqrt{5 k^2} \rfloor) // 2$，$b_k = a_k + k$，在任意大整数规模下零浮点误差。
- **环境说明**：沙箱内无头 Chromium 受 zygote 权限限制（`blocked_by_sandbox_chromium_zygote`），前端经 `node --check web/app.js` 校验，博弈引擎与 DP 验证经 `unittest` 全量通过。

## 真实参照项目与差距分析

- **[SageMath Combinatorial Game Theory](https://github.com/sagemath/sage)**：学术级组合博弈库；本项目以零依赖 Python + Canvas 呈现 Wythoff 冷态射线与实时 AI 对弈。
- **[SymPy `ntheory`](https://github.com/sympy/sympy)**：提供符号数论支持；本项目实现大整数精确 Beatty 序列并与 Sprague-Grundy mex 双向校验。
- **[OR-Tools / Game Solvers](https://github.com/google/or-tools)**：通用约束求解；本项目聚焦组合博弈必胜策略的可视化教学与实时交互。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
