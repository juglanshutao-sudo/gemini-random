# 外摆线与行星齿轮滚线交互工作室 (Epitrochoid Gear Studio)

- **批次 / 槽位**: `20270101-g43d` / `P10`
- **类别**: `A` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `web/index.html` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
结合精确齿轮滚动运动学 Python 内核与 HTML5 Canvas 交互动画，实时演示外摆线/内摆线闭合圈数 r/gcd(R,r)、对称瓣数 R/gcd(R,r)、包络半径与数值弧长（心形线 R=r=d=1 弧长精确收敛至 16.0）。

## 核心机制与 V2 关键结论
V2 增加 NaN/Inf 有限性校验、补齐 R==r 退化单点内摆线单测，并修复前端暂停状态下 requestAnimationFrame 空转重绘问题。

## 参照项目与差距分析
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **整改摘要**: R5 指出 validate_spec 接受 NaN/Inf 臂长 d 且 web/app.js 暂停时持续重绘。V2 全部修复并通过 unittest 与 node --check 复验。
- **视觉检查**: `blocked_by_sandbox_chromium_zygote`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
