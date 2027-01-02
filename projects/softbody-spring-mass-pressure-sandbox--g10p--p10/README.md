# 2D Pressure Soft-Body Spring-Mass Physics Sandbox

- **批次 / 槽位**: `20261230-g10p` / `P10`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive 2D gas-pressure spring-mass soft-body simulator featuring ideal-gas internal pressure, structural/shear/bend springs, sub-stepped symplectic integration, and real-time area/energy telemetry.

## 核心机制

Sub-stepped integration (subDt <= 0.008), relative area floor (0.1 * restArea) preventing collapse singularity, maxSpeed velocity cap (<= 1200) preventing large-dt explosion, and strict dt/bounds guards.

## V2–V3 实测结果与验收结论

All Node ESM physics unit tests pass under 2s gravity compression and large-dt (0.1s) stress with finite positions, areaRatio=0.293 (above collapse floor), and bounded velocity (<=1200).

## V2 独立对抗评审整改摘要

- Added package.json ESM manifest, subDt <= 0.008 sub-stepping, relative area floor (0.1 * restArea), and maxSpeed velocity cap.
- Added dt and bounds input guards and calibrated large-dt compression regression test.

## 参考项目与文献

- https://www.researchgate.net/publication/228574502_How_to_implement_a_pressure_soft_body_model
- https://arxiv.org/abs/physics/0407003
- https://github.com/nathanielbrookes/PressureSoftBodyPhysics
- https://github.com/smacke/pressure-softbody
