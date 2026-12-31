import math
from typing import Dict, List, Tuple

VALID_SYSTEMS = ("chen", "lu", "dadras")

def deriv(system: str, state: Tuple[float, float, float], params: Dict[str, float] = None) -> Tuple[float, float, float]:
    x, y, z = state
    p = params or {}
    if system == "chen":
        a, b, c = p.get("a", 35.0), p.get("b", 3.0), p.get("c", 28.0)
        return (a * (y - x), (c - a) * x - x * z + c * y, x * y - b * z)
    if system == "lu":
        a, b, c = p.get("a", 36.0), p.get("b", 3.0), p.get("c", 20.0)
        return (a * (y - x), -x * z + c * y, x * y - b * z)
    if system == "dadras":
        a, b, c, d, e = p.get("a", 3.0), p.get("b", 2.7), p.get("c", 1.7), p.get("d", 2.0), p.get("e", 9.0)
        return (y - a * x + b * y * z, c * y - x * z + z, d * x * y - e * z)
    raise ValueError(f"Unknown attractor system: {system}")

def rk4_step(system: str, state: Tuple[float, float, float], dt: float, params: Dict[str, float] = None) -> Tuple[float, float, float]:
    if system not in VALID_SYSTEMS:
        raise ValueError(f"Unknown attractor system: {system}")
    k1 = deriv(system, state, params)
    s2 = tuple(state[i] + 0.5 * dt * k1[i] for i in range(3))
    k2 = deriv(system, s2, params)
    s3 = tuple(state[i] + 0.5 * dt * k2[i] for i in range(3))
    k3 = deriv(system, s3, params)
    s4 = tuple(state[i] + dt * k3[i] for i in range(3))
    k4 = deriv(system, s4, params)
    return tuple(state[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3))

def integrate(system: str, steps: int = 2000, dt: float = 0.004, state0: Tuple[float, float, float] = (1.0, 1.0, 1.0), params: Dict[str, float] = None) -> List[Tuple[float, float, float]]:
    if system not in VALID_SYSTEMS:
        raise ValueError(f"Unknown attractor system: {system}")
    pts = [state0]
    s = state0
    for _ in range(steps):
        s = rk4_step(system, s, dt, params)
        if not all(math.isfinite(v) for v in s):
            raise OverflowError("Trajectory diverged to non-finite values")
        pts.append(s)
    return pts

def estimate_lyapunov(system: str, steps: int = 1500, dt: float = 0.004, params: Dict[str, float] = None) -> float:
    if system not in VALID_SYSTEMS:
        raise ValueError(f"Unknown attractor system: {system}")
    eps = 1e-6
    s1 = (1.0, 1.0, 1.0)
    s2 = (1.0 + eps, 1.0, 1.0)
    acc = 0.0
    for _ in range(steps):
        s1 = rk4_step(system, s1, dt, params)
        s2 = rk4_step(system, s2, dt, params)
        d = math.sqrt(sum((s2[i] - s1[i])**2 for i in range(3)))
        if d <= 0:
            break
        acc += math.log(d / eps)
        s2 = tuple(s1[i] + (s2[i] - s1[i]) * (eps / d) for i in range(3))
    return acc / (steps * dt)
