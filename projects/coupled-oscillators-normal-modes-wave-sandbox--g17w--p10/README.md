# 耦合振子链、简正模与行波/驻波交互物理沙盒

- **批次 / 槽位**: `20261230-g17w` / `P10`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `web/index.html`
- **独立评审**: 1 独立交互与系统评审 (Interactive/Systems QA)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

交互式 1D 耦合弹簧振子链物理沙盒（HTML5 Canvas + Python 引擎），支持固定端（Fixed-Fixed）与自由端（Free-Free）边界条件下的解析简正模激发、拍频叠加、Velocity Verlet 辛积分能量守恒监测以及实时 FFT 模态能量谱可视化。

## 核心机制

Python 后端与前端共享 Velocity Verlet 辛积分器与解析简正模公式，精确区分离散正弦基（Fixed-Fixed）与离散余弦基（Free-Free）边界条件，在无阻尼演化中保持机械能漂移 <1e-3。

## V2–V3 实测结果与验收结论

Python 单元测试 PASS（验证 Fixed/Free 边界能量守恒、解析模态正交与拍频激发），前端 JS 经 node --check 语法零错误；受容器 seccomp/zygote 限制无法启动无头 Chromium 截屏。

## V2 独立对抗评审整改摘要

- 修复前端 exciteBeat() 硬编码固定端正弦基导致自由端边界拍频失真的缺陷，统一按当前边界条件选择 DST/DCT 简正模。
- 补齐自由端刚体平移零模与能量守恒单元测试回归。

## 参考项目与文献

- https://openstax.org/books/university-physics-volume-1/pages/16-6-standing-waves-and-resonance
- https://ocw.mit.edu/courses/8-03sc-physics-iii-vibrations-and-waves-fall-2016/pages/part-i-mechanical-vibrations-and-waves/lecture-4/
- https://en.wikipedia.org/wiki/Normal_mode
