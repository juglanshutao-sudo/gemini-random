import math
from typing import Dict, List, Tuple


def rk4_integrate(f, y0: Tuple[float, float], t0: float, dt: float, steps: int) -> List[Tuple[float, float, float]]:
    if dt <= 0.0:
        raise ValueError("dt must be > 0")
    if steps < 1:
        raise ValueError("steps must be >= 1")
    t, (x, v) = float(t0), (float(y0[0]), float(y0[1]))
    out = [(t, x, v)]
    for _ in range(steps):
        k1x, k1v = f(t, x, v)
        k2x, k2v = f(t + 0.5 * dt, x + 0.5 * dt * k1x, v + 0.5 * dt * k1v)
        k3x, k3v = f(t + 0.5 * dt, x + 0.5 * dt * k2x, v + 0.5 * dt * k2v)
        k4x, k4v = f(t + dt, x + dt * k3x, v + dt * k3v)
        x += (dt / 6.0) * (k1x + 2 * k2x + 2 * k3x + k4x)
        v += (dt / 6.0) * (k1v + 2 * k2v + 2 * k3v + k4v)
        t += dt
        out.append((t, x, v))
    return out


def simulate_duffing(
    alpha: float = -1.0, beta: float = 1.0, delta: float = 0.2,
    gamma: float = 0.3, omega: float = 1.2,
    x0: float = 0.1, v0: float = 0.0, dt: float = 0.02, steps: int = 3000
) -> Dict:
    """V2 fix (R5 #1-2): validate omega > 0 and linearly interpolate exact stroboscopic t = k*T."""
    if omega <= 0.0:
        raise ValueError("Driving frequency omega must be > 0")

    def f(t, x, v):
        return (v, -delta * v - alpha * x - beta * (x ** 3) + gamma * math.cos(omega * t))

    traj = rk4_integrate(f, (x0, v0), 0.0, dt, steps)
    T = 2.0 * math.pi / omega
    poincare: List[Tuple[float, float]] = []
    next_k = 1
    for i in range(1, len(traj)):
        t_prev, x_prev, v_prev = traj[i - 1]
        t_curr, x_curr, v_curr = traj[i]
        while next_k * T <= t_curr + 1e-12:
            t_target = next_k * T
            frac = (t_target - t_prev) / max(1e-15, t_curr - t_prev)
            frac = min(1.0, max(0.0, frac))
            xp = x_prev + frac * (x_curr - x_prev)
            vp = v_prev + frac * (v_curr - v_prev)
            poincare.append((xp, vp))
            next_k += 1
    return {"trajectory": traj, "poincare": poincare, "period": T}


def simulate_vanderpol(mu: float = 1.5, x0: float = 0.2, v0: float = 0.0, dt: float = 0.02, steps: int = 2500) -> Dict:
    def f(t, x, v):
        return (v, mu * (1.0 - x * x) * v - x)
    traj = rk4_integrate(f, (x0, v0), 0.0, dt, steps)
    return {"trajectory": traj, "mu": mu}
