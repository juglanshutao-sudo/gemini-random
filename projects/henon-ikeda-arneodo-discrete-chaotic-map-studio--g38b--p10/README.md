# 离散混沌映射交互实验室 (Hénon / Ikeda / Arneodo 吸引子与李雅普诺夫谱)

- **批次 / 槽位**: `20261231-g38b` / `P10`
- **分类**: `A` | **探索研发**: `False` | **真实需求**: `False`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `web/index.html`

## 简介
集 Python 数值内核与 HTML5 Canvas 交互前端于一体的离散/低维混沌吸引子实验室，支持 Hénon 映射、Ikeda 光学谐振腔映射与 Arneodo 系统的实时相图渲染、分岔参数调节与 Benettin 李雅普诺夫指数估计。

## 核心机制与 V2 整改实测
V2 响应 R5 QA 评审，修复 henon_lyapunov(steps<=0) 除零异常、为 Ikeda 迭代增加发散/非有限值防护、将前端 Arneodo 积分升级为 RK4 消除 Euler 漂移，并完成 Python 单测与 node --check 前端语法复验。

## 参照项目与差距分析
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

**差距分析**: 现有吸引子可视化多侧重单一连续系统且缺少同步李雅普诺夫谱校验；本作品结合 Hénon/Ikeda/Arneodo 三类系统与 Python 数值核验。

## 独立对抗评审摘要
- **评审覆盖**: 1 independent adversarial reviewer (R5 Functional & Code QA)
- **视觉检查**: `blocked_by_sandbox_chromium_zygote`
- **结论**: R5 发现 henon_lyapunov(steps=0) 除零崩溃、Ikeda 大参数发散未截断及前端 Arneodo 使用 Euler 积分产生数值漂移。V2 全部修复并补充边界单测。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
