"""Coupled Kuramoto Phase Oscillator Sandbox V2 (validated inputs + RK4 integrator)."""
import numpy as np

def order_parameter(theta: np.ndarray) -> tuple[float, float]:
    z = np.mean(np.exp(1j * theta))
    return float(np.abs(z)), float(np.angle(z))

def simulate_kuramoto(n: int = 40, K: float = 2.0, dt: float = 0.05, steps: int = 200, seed: int = 0) -> dict:
    if n < 1:
        raise ValueError("n must be >= 1")
    if dt <= 0:
        raise ValueError("dt must be > 0")
    if steps < 0:
        raise ValueError("steps must be >= 0")
    rng = np.random.default_rng(seed)
    theta = rng.uniform(0.0, 2.0 * np.pi, size=n)
    omega = rng.normal(0.0, 0.5, size=n)
    r_hist = []

    def rhs(th):
        diff = th[None, :] - th[:, None]
        return omega + (K / n) * np.sum(np.sin(diff), axis=1)

    for _ in range(steps):
        k1 = rhs(theta)
        k2 = rhs(theta + 0.5 * dt * k1)
        k3 = rhs(theta + 0.5 * dt * k2)
        k4 = rhs(theta + dt * k3)
        theta = (theta + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)) % (2.0 * np.pi)
        r, _ = order_parameter(theta)
        r_hist.append(r)
    if not r_hist:
        r_hist.append(order_parameter(theta)[0])
    return {"theta": theta.tolist(), "r_history": r_hist, "final_r": r_hist[-1]}
