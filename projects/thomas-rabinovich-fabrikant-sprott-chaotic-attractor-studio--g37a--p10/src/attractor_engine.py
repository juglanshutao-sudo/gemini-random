import math
import numpy as np


def rhs_thomas(s, b=0.208186):
    x, y, z = s
    return np.array([math.sin(y) - b * x, math.sin(z) - b * y, math.sin(x) - b * z], dtype=np.float64)


def rhs_rabinovich_fabrikant(s, alpha=0.14, gamma=0.10):
    x, y, z = s
    return np.array([
        y * (z - 1.0 + x * x) + gamma * x,
        x * (3.0 * z + 1.0 - x * x) + gamma * y,
        -2.0 * z * (alpha + x * y),
    ], dtype=np.float64)


def rhs_sprott_b(s, a=0.4, b=1.2, c=1.0):
    x, y, z = s
    return np.array([a * y * z, x - b * y, c - x * y], dtype=np.float64)


SYSTEMS = {
    "thomas": (rhs_thomas, np.array([0.1, 0.0, 0.0]), 0.05),
    "rabinovich_fabrikant": (rhs_rabinovich_fabrikant, np.array([-1.0, 0.0, 0.5]), 0.01),
    "sprott_b": (rhs_sprott_b, np.array([0.1, 0.1, 0.1]), 0.02),
}


def rk4_step(f, s, dt):
    k1 = f(s)
    k2 = f(s + 0.5 * dt * k1)
    k3 = f(s + 0.5 * dt * k2)
    k4 = f(s + dt * k3)
    return s + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


def integrate_trajectory(name: str, steps: int = 1000, dt: float = None):
    if name not in SYSTEMS:
        raise ValueError(f"Unknown system: {name}")
    if isinstance(steps, bool) or not isinstance(steps, int) or steps <= 0:
        raise ValueError("steps must be a positive integer")
    f, s0, default_dt = SYSTEMS[name]
    dt = default_dt if dt is None else float(dt)
    if not math.isfinite(dt) or dt <= 0.0:
        raise ValueError("dt must be finite and > 0")
    traj = np.zeros((steps + 1, 3), dtype=np.float64)
    traj[0] = s0
    for i in range(steps):
        traj[i + 1] = rk4_step(f, traj[i], dt)
    return traj


def estimate_lyapunov(name: str, steps: int = 1500, eps: float = 1e-7) -> float:
    if name not in SYSTEMS:
        raise ValueError(f"Unknown system: {name}")
    if isinstance(steps, bool) or not isinstance(steps, int) or steps <= 0:
        raise ValueError("steps must be a positive integer")
    if not math.isfinite(eps) or eps <= 0.0:
        raise ValueError("eps must be finite and > 0")
    f, s0, dt = SYSTEMS[name]
    s1 = s0.copy()
    s2 = s0 + np.array([eps, 0.0, 0.0])
    acc = 0.0
    valid = 0
    for _ in range(steps):
        s1 = rk4_step(f, s1, dt)
        s2 = rk4_step(f, s2, dt)
        d = float(np.linalg.norm(s2 - s1))
        if d > 1e-15 and math.isfinite(d):
            acc += math.log(d / eps)
            s2 = s1 + (eps / d) * (s2 - s1)
            valid += 1
        else:
            s2 = s1 + np.array([eps, 0.0, 0.0])
    return acc / max(1, valid * dt)
