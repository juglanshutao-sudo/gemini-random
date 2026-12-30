# Double Pendulum Chaos & Finite-Time Lyapunov Exponent Sandbox

- **批次 / 槽位**: `20261230-g12r` / `P10`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/Visual/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive Lagrangian double pendulum RK4 simulator with twin-trajectory butterfly-effect divergence, Hamiltonian energy conservation tracking, and Benettin finite-time Lyapunov exponent estimation.

## 核心机制

4th-order Runge-Kutta Lagrangian integrator, shared validateParams guard across derivatives() and totalEnergy(), angle-wrapped Benettin renormalization including final-step flush for short horizons, and interactive theta1/theta2/pause/reset UI with live Lyapunov readout.

## V2–V3 实测结果与验收结论

Node ESM V2 tests PASS: 2000-step RK4 energy drift < 1e-4 J, chaotic initial state [2.4,0,2.4,0] yields positive Lyapunov exponent (>0.2 s^-1), short 15-step horizon renormalizes cleanly, and negative mass throws RangeError.

## V2 独立对抗评审整改摘要

- Wired live estimateLyapunov, angle sliders, and Pause/Reset controls into index.html.
- Fixed estimateLyapunov short-step zero return via final-step renormalization + angle wrapping to [-pi, pi], and unified validateParams across derivatives() and totalEnergy().

## 参考项目与文献

- https://www.myphysicslab.com/pendulum/double-pendulum-en.html
- https://arxiv.org/pdf/chao-dyn/9406010
- https://www.semanticscholar.org/paper/Construction-of-higher-order-symplectic-integrators-Yoshida/2530b0f646813c87fd318d5831505c1676ded35c
- https://github.com/skeeto/double-pendulum
