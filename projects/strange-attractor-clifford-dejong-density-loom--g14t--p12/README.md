# 奇异吸引子高密度对数直方图织机 (Clifford / de Jong / Gumowski-Mira)

- **批次 / 槽位**: `20261230-g14t` / `P12`
- **类别 / 标签**: `B` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/Visual/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

实时百万点级二维离散混沌奇异吸引子生成艺术与密度渲染织机，内置 Clifford、Peter de Jong 与 Gumowski-Mira 三大吸引子族、对数密度色调映射、多款光谱调色板、自动视口边界估计与 PNG 高清导出。

## 核心机制

采用迭代轨道舍弃瞬态后进行百万级点累积的二维对数密度直方图渲染（log1p 归一化与 Gamma 曲线），并实时计算最大 Lyapunov 指数估算混沌强度；前端通过预采样 4000 点自动框定轨道边界，防止 Gumowski-Mira 大尺度轨道出屏。

## V2–V3 实测结果与验收结论

全部 V2 吸引子轨道生成、Gumowski-Mira 族、Lyapunov 指数估算、对数密度渲染及非有限发散轨道防护单测 PASS；前端同步接入 Gumowski-Mira 预设与自动边界缩放。

## V2 独立对抗评审整改摘要

- 在 Python 核心与 HTML 织机两端补齐 Gumowski-Mira 吸引子族及自动边界框缩放，彻底解决大范围轨道裁剪出屏问题。
- 增加非有限（NaN/Inf）发散轨道提前截断与安全提示，确保任意滑块参数下渲染与 Lyapunov 估算稳定。

## 参考项目与文献

- https://paulbourke.net/fractals/clifford/
- https://paulbourke.net/fractals/peterdejong/
- https://paulbourke.net/fractals/GumowskiMira/
- https://www.semanticscholar.org/paper/Recurrences-and-Discrete-Dynamic-Systems-Gumowski-Mira/3c9942ccdad2a3e93677fe27da234fd9e286fc78
- https://github.com/evoluteur/strange-attractors
