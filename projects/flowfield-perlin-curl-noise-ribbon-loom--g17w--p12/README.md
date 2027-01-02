# 2D Perlin 旋度噪声（Curl Noise）无散流场丝带织机

- **批次 / 槽位**: `20261230-g17w` / `P12`
- **类别 / 标签**: `B` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `web/index.html`
- **独立评审**: 1 独立交互与系统评审 (Interactive/Systems QA)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

基于 Bridson (SIGGRAPH 2007) 旋度噪声理论的 2D 无散矢量流场生成艺术与数值验证工坊，提供多倍频 fBm 势场、中心差分无散旋度场（∇·v ≈ 0）、RK4 丝带轨迹追踪及多色板实时渲染。

## 核心机制

通过有限差分计算 2D 标量势场 ψ 的旋度 v = (∂ψ/∂y, -∂ψ/∂x) 天然保证离散散度趋近于零，配合 RK4 积分器与参数边界校验防止数值退化。

## V2–V3 实测结果与验收结论

Python 单元测试 PASS（验证离散散度 |∇·v| < 1e-6、RK4 轨迹有限性与非法参数异常拦截），前端 JS 经 node --check 语法零错误。

## V2 独立对抗评审整改摘要

- 补齐 eps<=0、h<=0 与 octaves<1 的严格输入校验，消除除零与静默空场风险。
- 增补高倍频 fBm 散度守恒与非法参数单测覆盖。

## 参考项目与文献

- https://www.cs.ubc.ca/~rbridson/docs/bridson-siggraph2007-curlnoise.pdf
- https://people.csail.mit.edu/ericchan/bib/pdf/p681-perlin.pdf
- https://cs.nyu.edu/~perlin/noise/
