# 2D Rigid-Body SAT Collision & Impulse Sandbox

- **批次 / 槽位**: `20261230-g8m3` / `P10`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive 2D convex-polygon rigid-body physics sandbox implementing Separating Axis Theorem (SAT) collision detection, incident-face contact averaging, and sequential impulse resolution.

## 核心机制

SAT minimum translation vector, incident-face averaged contact support eliminating spurious flat-edge torque, resting restitution threshold, and finite dt guards.

## V2–V3 实测结果与验收结论

All Node ESM physics tests pass; flat-stacked box retains |angle| < 1e-4 under gravity.

## V2 独立对抗评审整改摘要

- Fixed incident-face averaged contact support to eliminate spurious corner torque on flat stacks.
- Added resting-contact restitution threshold and Number.isFinite(dt) guard.

## 参考项目与文献

- https://github.com/kaan0d/impulse
- https://github.com/erincatto/box2d-lite
- https://github.com/liabru/matter-js
- https://github.com/jahan-addison/pulse2d/blob/master/pulse2d/graphics/readme.md
