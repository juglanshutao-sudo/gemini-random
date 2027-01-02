# Schnakenberg 激活-抑制图灵斑图色散分析与 2D 反应扩散织布机

- **槽位 / 批次**: `P12` / `20261230-g20z`
- **分类**: `B` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `web/index.html`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `blocked_by_sandbox_chromium_zygote`）

## 简介

精确求解 Schnakenberg 反应-扩散体系在线性化雅可比下的色散关系 Re(λ(k²))，并在二维周期网格上实时演化图灵斑图（Python 数值核 + Web Canvas 实时渲染）。

## 核心机制

将线性色散判据（k=0 稳定且存在 k>0 不稳定带）与显式 5 点拉普拉斯 2D 周期 PDE 积分结合，内置二维显式扩散 CFL 稳定条件（max(Du,Dv)·dt/dx² ≤ 0.25）与双场有限性监测。

## V2–V3 实测结果与验收结论

V2 单元测试与 node --check 全通：验证 Du=0.05, Dv=1.0 时 k=0 稳定而 k>0 存在图灵失稳带且 650 步后空间标准差 >0.05；当 Dv=Du=0.2 时全波数色散 <0 且扰动衰减至 std<0.01；违反 CFL 条件时安全抛出 ValueError。

## V2 独立对抗评审整改摘要

- 补齐参数合法性校验、二维显式扩散 CFL 稳定守卫与 u/v 双场有限性检查。
- 新增 Dv<=Du 无图灵失稳衰减对照测试与 CFL 违规拒绝测试。

## 参考项目与文献

- https://royalsocietypublishing.org/rstb/article/237/641/37/112910/The-chemical-basis-of-morphogenesis
- https://pubmed.ncbi.nlm.nih.gov/537379/
- https://cbeentjes.github.io/files/Ramblings/PatternFormationSchnakenberg.pdf
- http://pcleon.if.ufrgs.br/pub/listas-sistdin/MurrayI.pdf
