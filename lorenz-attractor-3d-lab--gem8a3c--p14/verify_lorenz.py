#!/usr/bin/env python3
"""Numerical verification of Lorenz RK4 attractor bounds & Benettin maximal Lyapunov exponent (Batch 5 P14)."""
import json
import math
import unittest


def lorenz_deriv(p, sigma=10.0, rho=28.0, beta=8.0 / 3.0):
    x, y, z = p
    return [sigma * (y - x), x * (rho - z) - y, x * y - beta * z]


def rk4_step(p, dt=0.006, sigma=10.0, rho=28.0, beta=8.0 / 3.0):
    k1 = lorenz_deriv(p, sigma, rho, beta)
    k2 = lorenz_deriv([p[i] + 0.5 * dt * k1[i] for i in range(3)], sigma, rho, beta)
    k3 = lorenz_deriv([p[i] + 0.5 * dt * k2[i] for i in range(3)], sigma, rho, beta)
    k4 = lorenz_deriv([p[i] + dt * k3[i] for i in range(3)], sigma, rho, beta)
    return [p[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]


def estimate_lyapunov(steps=12000, dt=0.006, eps=1e-7):
    p = [1.0, 1.0, 1.0]
    for _ in range(2000):  # burn-in onto attractor
        p = rk4_step(p, dt)
    q = [p[0] + eps, p[1], p[2]]
    lyap_sum = 0.0
    max_r = 0.0
    for _ in range(steps):
        p = rk4_step(p, dt)
        q = rk4_step(q, dt)
        d = math.sqrt(sum((q[i] - p[i]) ** 2 for i in range(3)))
        lyap_sum += math.log(d / eps)
        # Renormalize perturbation along tangent vector (Benettin algorithm)
        q = [p[i] + (q[i] - p[i]) * (eps / d) for i in range(3)]
        max_r = max(max_r, math.sqrt(p[0] ** 2 + p[1] ** 2 + p[2] ** 2))
    lam1 = lyap_sum / (steps * dt)
    return {"max_radius": round(max_r, 3), "lyapunov_lambda1": round(lam1, 4), "all_finite": math.isfinite(lam1)}


class TestLorenzSim(unittest.TestCase):
    def test_attractor_bounded_and_chaotic_lyapunov(self):
        res = estimate_lyapunov()
        self.assertTrue(res["all_finite"])
        self.assertLess(res["max_radius"], 65.0)
        # Classic Lorenz maximal Lyapunov exponent is ~0.9056
        self.assertGreater(res["lyapunov_lambda1"], 0.75)
        self.assertLess(res["lyapunov_lambda1"], 1.05)


if __name__ == "__main__":
    print(json.dumps(estimate_lyapunov(), indent=2))
    unittest.main(verbosity=2)
