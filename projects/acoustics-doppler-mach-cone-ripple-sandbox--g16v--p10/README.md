# 二维声学多普勒效应与超音速马赫锥波前交互沙盒

- **批次 / 槽位**: `20261230-g16v` / `P10`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive & Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

纯浏览器 Canvas 声学波前沙盒 + Python 精确解析核，实时模拟亚音速、音速（M=1.0）与超音速（M>1.0）点声源发射的圆形波前、马赫锥包络角 μ=arcsin(1/M) 及可点击观察者处的实时多普勒频移。

## 核心机制

前端采用累加器 while(t>=nextEmit) 消除波前发射频率漂移，支持 Pause/Resume、Reset 与点击重定位观察者，后端 Python 引擎完整校验物理参数并验证波前包络相切精度。

## V2–V3 实测结果与验收结论

Python 单元测试 3/3 通过（含运动观察者、马赫角精度与非法参数 ValueError 校验），index.html 内联 JS 通过 node --check 语法校验。

## V2 独立对抗评审整改摘要

- 为 simulate_wavefronts 与 doppler_observed_frequency 补齐 c_sound>0、emit_rate>0、f_emit>=0、t_total>=0 严格校验，消除 emit_rate=0 除零崩溃。
- 修复前端 M=1.0 误标为 Subsonic（改为 Sonic (90°)）、修正波前发射累加器漂移，新增 Pause/Resume 按钮与窗口缩放边界钳制。

## 参考项目与文献

- https://openstax.org/books/university-physics-volume-1/pages/17-7-the-doppler-effect
- https://openstax.org/books/university-physics-volume-1/pages/17-8-shock-waves
- https://github.com/kousen/shockwaves
- https://physicsdaily.github.io/simulations/doppler-effect-beats/
