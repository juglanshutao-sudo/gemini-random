"""Chua's circuit double-scroll strange attractor RK4 integrator & Lyapunov estimator."""
from __future__ import annotations
import math
from typing import Dict, List, Tuple


def chua_diode(x: float, m0: float = -1.143, m1: float = -0.714) -> float:
    """Piecewise-linear Chua diode characteristic h(x)."""
    return m1 * x + 0.5 * (m0 - m1) * (abs(x + 1.0) - abs(x - 1.0))


def chua_deriv(state: Tuple[float, float, float], alpha: float = 15.6, beta: float = 28.0,
               m0: float = -1.143, m1: float = -0.714) -> Tuple[float, float, float]:
    x, y, z = state
    hx = chua_diode(x, m0, m1)
    dx = alpha * (y - x - hx)
    dy = x - y + z
    dz = -beta * y
    return (dx, dy, dz)


def rk4_step(state: Tuple[float, float, float], dt: float, alpha: float, beta: float, m0: float, m1: float):
    k1 = chua_deriv(state, alpha, beta, m0, m1)
    s2 = tuple(state[i] + 0.5 * dt * k1[i] for i in range(3))
    k2 = chua_deriv(s2, alpha, beta, m0, m1)
    s3 = tuple(state[i] + 0.5 * dt * k2[i] for i in range(3))
    k3 = chua_deriv(s3, alpha, beta, m0, m1)
    s4 = tuple(state[i] + dt * k3[i] for i in range(3))
    k4 = chua_deriv(s4, alpha, beta, m0, m1)
    return tuple(state[i] + (dt / 6.0) * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]) for i in range(3))


def simulate_chua(steps: int = 4000, dt: float = 0.01, alpha: float = 15.6, beta: float = 28.0,
                  m0: float = -1.143, m1: float = -0.714, init=(0.7, 0.0, 0.0)) -> Dict:
    s = tuple(init)
    pts: List[Tuple[float, float, float]] = []
    poincare: List[Tuple[float, float]] = []
    # Discard brief transient
    for _ in range(300):
        s = rk4_step(s, dt, alpha, beta, m0, m1)
    prev = s
    for _ in range(steps):
        s = rk4_step(s, dt, alpha, beta, m0, m1)
        pts.append(s)
        # Upward Poincare crossing of plane y = 0
        if prev[1] < 0.0 <= s[1]:
            t = -prev[1] / max(s[1] - prev[1], 1e-12)
            px = prev[0] + t * (s[0] - prev[0])
            pz = prev[2] + t * (s[2] - prev[2])
            poincare.append((px, pz))
        prev = s
    return {"points": pts, "poincare": poincare}


def estimate_largest_lyapunov(steps: int = 3000, dt: float = 0.01, alpha: float = 15.6, beta: float = 28.0,
                              m0: float = -1.143, m1: float = -0.714) -> float:
    """Benettin's renormalization method for the largest Lyapunov exponent."""
    s1 = (0.7, 0.0, 0.0)
    eps = 1e-7
    for _ in range(400):
        s1 = rk4_step(s1, dt, alpha, beta, m0, m1)
    s2 = (s1[0] + eps, s1[1], s1[2])
    log_sum = 0.0
    for _ in range(steps):
        s1 = rk4_step(s1, dt, alpha, beta, m0, m1)
        s2 = rk4_step(s2, dt, alpha, beta, m0, m1)
        dx, dy, dz = s2[0] - s1[0], s2[1] - s1[1], s2[2] - s1[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        if dist > 0.0:
            log_sum += math.log(dist / eps)
            scale = eps / dist
            s2 = (s1[0] + dx * scale, s1[1] + dy * scale, s1[2] + dz * scale)
    return log_sum / (steps * dt)
