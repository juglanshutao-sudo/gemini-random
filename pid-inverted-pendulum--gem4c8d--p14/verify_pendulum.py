#!/usr/bin/env python3
"""Numerical verification for PID vs LQR Inverted Pendulum Studio (Batch 3 P14)."""
import json
import math
import unittest


def deriv(st, u, M=1.0, m=0.2, L=0.6, g=9.81):
    x, v, th, w = st
    sinT, cosT = math.sin(th), math.cos(th)
    denom = M + m * sinT * sinT
    xdd = (u + m * sinT * (L * w * w - g * cosT)) / denom
    thdd = (-u * cosT - m * L * w * w * cosT * sinT + (M + m) * g * sinT) / (L * denom)
    return (v, xdd, w, thdd)


def step_rk4(st, u, dt):
    k1 = deriv(st, u)
    k2 = deriv(tuple(s + 0.5 * dt * k for s, k in zip(st, k1)), u)
    k3 = deriv(tuple(s + 0.5 * dt * k for s, k in zip(st, k2)), u)
    k4 = deriv(tuple(s + dt * k for s, k in zip(st, k3)), u)
    return tuple(
        s + (dt / 6.0) * (a + 2 * b + 2 * c + d)
        for s, a, b, c, d in zip(st, k1, k2, k3, k4)
    )


def simulate(mode: str, steps: int = 800, dt: float = 0.01):
    st = (0.0, 0.0, 0.18, 0.0)
    for _ in range(steps):
        x, v, th, w = st
        if mode == "lqr":
            # Exact continuous-time ARE LQR gain K for Q=diag(4,1,40,4), R=0.5
            u = 2.8284 * x + 4.4874 * v + 43.2251 * th + 10.3445 * w
            u = max(-35.0, min(35.0, u))
        elif mode == "pid":
            u = 48.0 * th + 10.0 * w + 2.0 * x + 3.0 * v
            u = max(-35.0, min(35.0, u))
        else:
            u = 0.0
        st = step_rk4(st, u, dt)
    return {"final_theta_rad": round(st[2], 5), "final_x": round(st[0], 4)}


class TestPendulum(unittest.TestCase):
    def test_lqr_stabilizes_upright(self):
        lqr = simulate("lqr")
        pid = simulate("pid")
        off = simulate("off")
        self.assertLess(abs(lqr["final_theta_rad"]), 0.01)
        self.assertLess(abs(lqr["final_x"]), 0.02)
        self.assertLess(abs(pid["final_theta_rad"]), 0.02)
        self.assertGreater(abs(off["final_theta_rad"]), 1.0)


if __name__ == "__main__":
    print(json.dumps({"lqr": simulate("lqr"), "pid": simulate("pid"), "open_loop": simulate("off")}, indent=2))
    unittest.main(verbosity=2)
