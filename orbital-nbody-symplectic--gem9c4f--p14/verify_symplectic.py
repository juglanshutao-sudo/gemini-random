#!/usr/bin/env python3
"""500-orbit Kepler conservation verifier: Symplectic Velocity-Verlet vs Explicit Euler vs RK4."""
import json
import math
import sys


def acc(x: float, y: float):
    r2 = x * x + y * y
    r3 = r2 * math.sqrt(r2)
    return -x / r3, -y / r3


def energy(x: float, y: float, vx: float, vy: float) -> float:
    return 0.5 * (vx * vx + vy * vy) - 1.0 / math.hypot(x, y)


def ang_mom(x: float, y: float, vx: float, vy: float) -> float:
    return x * vy - y * vx


def run_integrator(method: str, e: float = 0.6, dt: float = 0.025, orbits: int = 500) -> dict:
    x, y = 1.0 - e, 0.0
    vx, vy = 0.0, math.sqrt((1.0 + e) / (1.0 - e))
    e0 = energy(x, y, vx, vy)
    l0 = ang_mom(x, y, vx, vy)
    n_steps = int(round(orbits * 2.0 * math.pi / dt))
    max_de = 0.0
    max_dl = 0.0
    ax, ay = acc(x, y)  # Cached for Verlet (1 force eval/step)
    force_evals = 1 if method == "verlet" else 0
    for _ in range(n_steps):
        if method == "euler":
            ax, ay = acc(x, y)
            force_evals += 1
            x += vx * dt
            y += vy * dt
            vx += ax * dt
            vy += ay * dt
        elif method == "verlet":
            x += vx * dt + 0.5 * ax * dt * dt
            y += vy * dt + 0.5 * ay * dt * dt
            ax2, ay2 = acc(x, y)
            force_evals += 1
            vx += 0.5 * (ax + ax2) * dt
            vy += 0.5 * (ay + ay2) * dt
            ax, ay = ax2, ay2
        else:
            a1x, a1y = acc(x, y)
            x2, y2, vx2, vy2 = x + 0.5 * dt * vx, y + 0.5 * dt * vy, vx + 0.5 * dt * a1x, vy + 0.5 * dt * a1y
            a2x, a2y = acc(x2, y2)
            x3, y3, vx3, vy3 = x + 0.5 * dt * vx2, y + 0.5 * dt * vy2, vx + 0.5 * dt * a2x, vy + 0.5 * dt * a2y
            a3x, a3y = acc(x3, y3)
            x4, y4, vx4, vy4 = x + dt * vx3, y + dt * vy3, vx + dt * a3x, vy + dt * a3y
            a4x, a4y = acc(x4, y4)
            force_evals += 4
            x += (dt / 6.0) * (vx + 2 * vx2 + 2 * vx3 + vx4)
            y += (dt / 6.0) * (vy + 2 * vy2 + 2 * vy3 + vy4)
            vx += (dt / 6.0) * (a1x + 2 * a2x + 2 * a3x + a4x)
            vy += (dt / 6.0) * (a1y + 2 * a2y + 2 * a3y + a4y)
        max_de = max(max_de, abs(energy(x, y, vx, vy) - e0))
        max_dl = max(max_dl, abs(ang_mom(x, y, vx, vy) - l0))
    return {
        "dt": dt,
        "force_evals": force_evals,
        "final_energy_drift": round(abs(energy(x, y, vx, vy) - e0), 8),
        "max_energy_drift": round(max_de, 8),
        "max_ang_mom_drift": round(max_dl, 10),
    }


def main() -> int:
    # Equal force-evaluation budget: Euler & Verlet (1 eval/step, dt=0.025) vs RK4 (4 evals/step, dt=0.100)
    res = {
        "euler_dt0025": run_integrator("euler", dt=0.025, orbits=500),
        "verlet_dt0025": run_integrator("verlet", dt=0.025, orbits=500),
        "rk4_equal_evals_dt0100": run_integrator("rk4", dt=0.100, orbits=500),
        "rk4_equal_dt0025": run_integrator("rk4", dt=0.025, orbits=500),
    }
    assert res["verlet_dt0025"]["max_ang_mom_drift"] < 1e-8, f"Verlet L drift too high: {res['verlet_dt0025']}"
    assert res["euler_dt0025"]["final_energy_drift"] > 0.1, f"Expected Euler blowup: {res['euler_dt0025']}"
    assert res["verlet_dt0025"]["final_energy_drift"] < 0.01, f"Verlet energy drift too high: {res['verlet_dt0025']}"
    assert res["verlet_dt0025"]["final_energy_drift"] < res["rk4_equal_evals_dt0100"]["final_energy_drift"], (
        f"Expected Verlet to beat equal-force-eval RK4 over 500 orbits: {res}"
    )
    print(json.dumps({"orbits": 500, "eccentricity": 0.6, "results": res, "status": "PASS"}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
