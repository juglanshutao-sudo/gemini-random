import math
from typing import List, Tuple


def rk4_integrate(deriv, y0: Tuple[float, float], t0: float, dt: float, steps: int) -> List[Tuple[float, float, float]]:
    t = float(t0)
    x, v = float(y0[0]), float(y0[1])
    out = [(t, x, v)]
    for _ in range(steps):
        k1x, k1v = deriv(t, x, v)
        k2x, k2v = deriv(t + 0.5 * dt, x + 0.5 * dt * k1x, v + 0.5 * dt * k1v)
        k3x, k3v = deriv(t + 0.5 * dt, x + 0.5 * dt * k2x, v + 0.5 * dt * k2v)
        k4x, k4v = deriv(t + dt, x + dt * k3x, v + dt * k3v)
        x += (dt / 6.0) * (k1x + 2.0 * k2x + 2.0 * k3x + k4x)
        v += (dt / 6.0) * (k1v + 2.0 * k2v + 2.0 * k3v + k4v)
        t += dt
        out.append((t, x, v))
    return out


def simulate_duffing(delta: float = 0.25, alpha: float = -1.0, beta: float = 1.0,
                     gamma: float = 0.35, omega: float = 1.2,
                     y0: Tuple[float, float] = (0.1, 0.0), dt: float = 0.01, steps: int = 4000):
    def f(t, x, v):
        return v, -delta * v - alpha * x - beta * (x ** 3) + gamma * math.cos(omega * t)
    traj = rk4_integrate(f, y0, 0.0, dt, steps)
    # Poincaré section stroboscopic samples every T = 2*pi/omega
    T = 2.0 * math.pi / max(1e-9, omega)
    step_per_T = max(1, int(round(T / dt)))
    poincare = [(x, v) for idx, (_, x, v) in enumerate(traj) if idx > 0 and idx % step_per_T == 0]
    return {"trajectory": traj, "poincare": poincare, "period": T}


def simulate_vanderpol(mu: float = 2.0, y0: Tuple[float, float] = (0.2, 0.0),
                       dt: float = 0.01, steps: int = 4000):
    def f(t, x, v):
        return v, mu * (1.0 - x * x) * v - x
    traj = rk4_integrate(f, y0, 0.0, dt, steps)
    tail = traj[steps // 2:]
    amp = max(abs(x) for _, x, _ in tail)
    return {"trajectory": traj, "limit_cycle_amp": amp}


def duffing_energy(x: float, v: float, alpha: float, beta: float) -> float:
    return 0.5 * v * v + 0.5 * alpha * x * x + 0.25 * beta * (x ** 4)
