# 2D Planar Inverse Kinematics Sandbox: FABRIK vs CCD vs Damped Least Squares

- **批次 / 槽位**: `20261230-g9k4` / `P10`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive 2D multi-joint robot arm inverse kinematics sandbox comparing FABRIK, Cyclic Coordinate Descent (CCD), and Jacobian Damped Least Squares (DLS) in real time.

## 核心机制

Zero-collapse FABRIK solver with coincident-joint fallback unit direction, shared chain validator, uniform DLS step scaling with det<1e-18 singularity guard, and degenerate atan2 skip in CCD.

## V2–V3 实测结果与验收结论

All V2 Node.js unit tests for FABRIK, CCD, and DLS pass including coincident-joint edge cases and strict link-length conservation.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER FABRIK coincident-joint link collapse via r<1e-9 fallback unit direction.
- Added shared validateChain helper, DLS det<1e-18 singularity guard with uniform step scaling, and CCD degenerate atan2 skip.

## 参考项目与文献

- https://www.andreasaristidou.com/publications/papers/FABRIK.pdf
- https://andreasaristidou.com/FABRIK
- https://github.com/chFleschutz/inverse-kinematics-algorithms
- https://github.com/stuxnet33/inverse-kinematics
- https://github.com/ekorudiawan/CCD-Inverse-Kinematics-2D
