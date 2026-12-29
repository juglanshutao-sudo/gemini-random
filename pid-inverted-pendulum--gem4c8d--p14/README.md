# PID vs LQR Inverted Pendulum Studio (`pid-inverted-pendulum--gem4c8d--p14`)

- **Batch**: `20261230-gem-4c8d` | **Slot**: `P14` | **Category**: `F` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html` | **Independent Reviews**: `1`

## Overview

Interactive nonlinear RK4 cart-pole inverted pendulum comparing exact continuous-time ARE LQR state-feedback vs full-state PD/PID control under impulse kicks, paired with Python numerical parity verification.

## References

- [Steve Brunton — Control Bootcamp: Inverted Pendulum on a Cart (LQR)](https://databookuw.com/)
- [Tedrake — Underactuated Robotics (MIT 6.832)](https://underactuated.mit.edu/acrobot.html)
- [SciPy solve_continuous_are Documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.solve_continuous_are.html)

## V0–V3 Iteration & Independent Review Log

- **V0**: Initial architecture, claim registration on lab/coordination, and minimal runnable scaffold.
- **V1**: Complete core implementation, interactive UI/CLI, automated unit tests, and exploratory benchmarks.
- **V2**: V1 testing caught gravity-sign inversion; fixed with exact Euler-Lagrange EOM and SciPy ARE LQR gain K. Reviewers B & C PASS: verified 4-decimal ARE parity, impulse kick recovery (LQR |th|<0.0004, |x|<0.005 even from th0=0.35 + kick; PD settles slower on cart x).
- **V3**: Applied all Critical/Major fixes, full regression suite PASS (10/10 Python suites + 7/7 HTML node --check), catalog & compliance verified.
