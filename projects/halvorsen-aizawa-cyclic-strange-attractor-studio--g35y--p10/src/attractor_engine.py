"""Halvorsen & Aizawa 3D Strange Attractor RK4 Integrator + Lyapunov Estimator (V2 hardened)."""
from __future__ import annotations
import argparse
import json
import math
from typing import List, Tuple


def halvorsen_deriv(x: float, y: float, z: float, a: float = 1.4) -> Tuple[float, float, float]:
    return (
        -a * x - 4.0 * y - 4.0 * z - y * y,
        -a * y - 4.0 * z - 4.0 * x - z * z,
        -a * z - 4.0 * x - 4.0 * y - x * x,
    )


def aizawa_deriv(x: float, y: float, z: float, a: float = 0.95, b: float = 0.7, c: float = 0.6,
                 d: float = 3.5, e: float = 0.25, f: float = 0.1) -> Tuple[float, float, float]:
    return (
        (z - b) * x - d * y,
        d * x + (z - b) * y,
        c + a * z - (z ** 3) / 3.0 - (x * x + y * y) * (1.0 + e * z) + f * z * (x ** 3),
    )


def rk4_step(system: str, state: Tuple[float, float, float], dt: float, param_a: float) -> Tuple[float, float, float]:
    if system == "halvorsen":
        fn = lambda x, y, z: halvorsen_deriv(x, y, z, param_a)
    elif system == "aizawa":
        fn = lambda x, y, z: aizawa_deriv(x, y, z, a=param_a)
    else:
        raise ValueError(f"Unknown system: {system}")
    x, y, z = state
    k1 = fn(x, y, z)
    k2 = fn(x + 0.5 * dt * k1[0], y + 0.5 * dt * k1[1], z + 0.5 * dt * k1[2])
    k3 = fn(x + 0.5 * dt * k2[0], y + 0.5 * dt * k2[1], z + 0.5 * dt * k2[2])
    k4 = fn(x + dt * k3[0], y + dt * k3[1], z + dt * k3[2])
    return (
        x + (dt / 6.0) * (k1[0] + 2.0 * k2[0] + 2.0 * k3[0] + k4[0]),
        y + (dt / 6.0) * (k1[1] + 2.0 * k2[1] + 2.0 * k3[1] + k4[1]),
        z + (dt / 6.0) * (k1[2] + 2.0 * k2[2] + 2.0 * k3[2] + k4[2]),
    )


def integrate(system: str = "halvorsen", steps: int = 3000, dt: float = 0.005, param_a: float | None = None) -> List[Tuple[float, float, float]]:
    if system not in ("halvorsen", "aizawa"):
        raise ValueError(f"Unknown system: {system}")
    if steps <= 0 or dt <= 0.0:
        raise ValueError("steps and dt must be positive")
    a = (1.4 if system == "halvorsen" else 0.95) if param_a is None else float(param_a)
    state = (-1.48, -1.51, 2.04) if system == "halvorsen" else (0.1, 0.0, 0.0)
    traj = [state]
    for _ in range(steps):
        state = rk4_step(system, state, dt, a)
        if not all(math.isfinite(v) for v in state):
            break
        traj.append(state)
    return traj


def estimate_lyapunov(system: str = "halvorsen", steps: int = 4000, dt: float = 0.005) -> float:
    if system not in ("halvorsen", "aizawa"):
        raise ValueError(f"Unknown system: {system}")
    if steps <= 0 or dt <= 0.0:
        raise ValueError("steps and dt must be positive")
    a = 1.4 if system == "halvorsen" else 0.95
    s1 = (-1.48, -1.51, 2.04) if system == "halvorsen" else (0.1, 0.0, 0.0)
    eps = 1e-7
    s2 = (s1[0] + eps, s1[1], s1[2])
    acc = 0.0
    done = 0
    for _ in range(steps):
        s1 = rk4_step(system, s1, dt, a)
        s2 = rk4_step(system, s2, dt, a)
        dx, dy, dz = s2[0] - s1[0], s2[1] - s1[1], s2[2] - s1[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        if not math.isfinite(dist) or dist <= 0.0:
            break
        acc += math.log(dist / eps)
        scale = eps / dist
        s2 = (s1[0] + dx * scale, s1[1] + dy * scale, s1[2] + dz * scale)
        done += 1
    return acc / (done * dt) if done > 0 else float("nan")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Halvorsen & Aizawa Strange Attractor RK4 Engine")
    ap.add_argument("--system", choices=["halvorsen", "aizawa"], default="halvorsen")
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--dt", type=float, default=0.005)
    args = ap.parse_args()
    pts = integrate(args.system, args.steps, args.dt)
    lyap = estimate_lyapunov(args.system, args.steps, args.dt)
    print(json.dumps({"system": args.system, "points": len(pts), "lyapunov": round(lyap, 4)}))
