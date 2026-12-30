# 二维标量波动方程 FDTD 干涉与衍射交互沙盒

- **批次 / 槽位**: `20261230-g13s` / `P10`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/Visual/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

基于二维二阶时域有限差分（FDTD）与一阶 Mur 吸收边界条件的物理波动交互沙盒，支持双缝衍射、点源干涉、障碍物绘制与实时衍射屏光强分布曲线观察，附带可验证 CFL 稳定性的 Python 参考引擎。

## 核心机制

严格满足 Courant–Friedrichs–Lewy（CFL）稳定条件，采用一阶 Mur 边界吸收并补全四角对角更新公式抑制边角虚假反射，右侧实时累计屏幕时间平均光强 $I(y)$ 呈现明暗干涉条纹。

## V2–V3 实测结果与验收结论

全部 V2 波动方程与边界条件单元测试 PASS：CFL 稳定性、四角 Mur 吸收边界能量衰减、双缝时间平均光强探测器剖面与能量守恒校验均通过（注：无头浏览器截图因容器 seccomp/zygote 限制如实标记）。

## V2 独立对抗评审整改摘要

- 补齐四个网格角落的对角一阶 Mur 吸收边界更新，显著降低角点残留反射伪影。
- 在 Python 引擎与 HTML 交互画布中新增实时衍射屏光强剖面（detector intensity profile）采样与可视化叠加。

## 参考项目与文献

- https://www.semanticscholar.org/paper/Absorbing-Boundary-Conditions-for-the-Approximation-Mur/008d140ab2aad3a95380207f47f2c8a08497f7a2
- https://web.stanford.edu/class/cme324/classics/courant-friedrichs-lewy.pdf
- https://home.cc.umanitoba.ca/~lovetrij/cECE7810/Papers/Yee%201966%20HiRes.pdf
- https://github.com/nagataniyoshiki/FDTD_processing
- https://github.com/barntsen/PyAc2d
