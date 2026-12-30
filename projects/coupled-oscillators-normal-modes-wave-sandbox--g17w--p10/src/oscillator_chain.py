"""Coupled Spring-Mass Chain & Normal Modes Physics Engine."""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from typing import List, Tuple

import numpy as np


@dataclass
class ChainConfig:
    n_masses: int = 12
    mass: float = 1.0
    stiffness: float = 25.0
    damping: float = 0.0
    boundary: str = "fixed"  # "fixed" or "free"
    dt: float = 0.005


class CoupledOscillatorChain:
    """1D chain of N equal masses coupled by Hookean springs."""

    def __init__(self, cfg: ChainConfig) -> None:
        if cfg.n_masses < 2:
            raise ValueError("n_masses must be >= 2")
        if cfg.mass <= 0 or cfg.stiffness <= 0 or cfg.dt <= 0:
            raise ValueError("mass, stiffness, and dt must be positive")
        if cfg.damping < 0:
            raise ValueError("damping must be >= 0")
        if cfg.boundary not in ("fixed", "free"):
            raise ValueError("boundary must be 'fixed' or 'free'")
        self.cfg = cfg
        self.x = np.zeros(cfg.n_masses, dtype=np.float64)
        self.v = np.zeros(cfg.n_masses, dtype=np.float64)
        self.time = 0.0
        self.K = self._build_stiffness_matrix()
        self.omegas, self.modes = self._compute_normal_modes()

    def _build_stiffness_matrix(self) -> np.ndarray:
        n = self.cfg.n_masses
        k = self.cfg.stiffness
        K = np.zeros((n, n), dtype=np.float64)
        for i in range(n):
            if i > 0:
                K[i, i] += k
                K[i, i - 1] -= k
            elif self.cfg.boundary == "fixed":
                K[i, i] += k
            if i < n - 1:
                K[i, i] += k
                K[i, i + 1] -= k
            elif self.cfg.boundary == "fixed":
                K[i, i] += k
        return K

    def _compute_normal_modes(self) -> Tuple[np.ndarray, np.ndarray]:
        evals, evecs = np.linalg.eigh(self.K / self.cfg.mass)
        evals = np.clip(evals, 0.0, None)
        return np.sqrt(evals), evecs

    def analytical_fixed_omega(self, mode_index_1based: int) -> float:
        """Exact analytical angular frequency for fixed-fixed boundary."""
        if self.cfg.boundary != "fixed":
            raise ValueError("Analytical fixed formula requires fixed boundary")
        n = self.cfg.n_masses
        return 2.0 * math.sqrt(self.cfg.stiffness / self.cfg.mass) * math.sin(
            mode_index_1based * math.pi / (2.0 * (n + 1))
        )

    def analytical_free_omega(self, mode_index_1based: int) -> float:
        if self.cfg.boundary != "free":
            raise ValueError("Analytical free formula requires free boundary")
        n = self.cfg.n_masses
        return 2.0 * math.sqrt(self.cfg.stiffness / self.cfg.mass) * math.sin(
            (mode_index_1based - 1) * math.pi / (2.0 * n)
        )

    def excite_normal_mode(self, mode_idx: int, amplitude: float = 1.0) -> None:
        if not (0 <= mode_idx < self.cfg.n_masses):
            raise IndexError("mode_idx out of range")
        vec = self.modes[:, mode_idx]
        max_abs = float(np.max(np.abs(vec))) or 1.0
        self.x = amplitude * (vec / max_abs)
        self.v = np.zeros_like(self.x)
        self.time = 0.0

    def pluck_mass(self, idx: int, amplitude: float = 1.0) -> None:
        if not (0 <= idx < self.cfg.n_masses):
            raise IndexError("mass index out of range")
        self.x = np.zeros(self.cfg.n_masses, dtype=np.float64)
        self.v = np.zeros(self.cfg.n_masses, dtype=np.float64)
        self.x[idx] = amplitude
        self.time = 0.0

    def acceleration(self, x: np.ndarray, v: np.ndarray) -> np.ndarray:
        return -(self.K @ x + self.cfg.damping * v) / self.cfg.mass

    def step(self, steps: int = 1) -> None:
        if steps < 0:
            raise ValueError('steps must be >= 0')
        dt = self.cfg.dt
        for _ in range(steps):
            a0 = self.acceleration(self.x, self.v)
            x_next = self.x + self.v * dt + 0.5 * a0 * dt * dt
            # Implicit damping correction for Velocity-Verlet stability
            a_el = -(self.K @ x_next) / self.cfg.mass
            denom = 1.0 + 0.5 * (self.cfg.damping / self.cfg.mass) * dt
            v_next = (self.v + 0.5 * (a0 + a_el) * dt) / denom
            self.x = x_next
            self.v = v_next
            self.time += dt

    def energies(self) -> Tuple[float, float, float]:
        ke = 0.5 * self.cfg.mass * float(np.dot(self.v, self.v))
        pe = 0.5 * float(self.x @ self.K @ self.x)
        return ke, pe, ke + pe

    def modal_energies(self) -> np.ndarray:
        q = self.modes.T @ self.x
        q_dot = self.modes.T @ self.v
        return 0.5 * self.cfg.mass * (q_dot ** 2 + (self.omegas ** 2) * (q ** 2))


def main() -> None:
    ap = argparse.ArgumentParser(description="Coupled Oscillator Chain CLI")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--mode", type=int, default=1, help="1-based normal mode")
    ap.add_argument("--steps", type=int, default=2000)
    args = ap.parse_args()
    chain = CoupledOscillatorChain(ChainConfig(n_masses=args.n))
    chain.excite_normal_mode(args.mode - 1, amplitude=1.0)
    _, _, e0 = chain.energies()
    chain.step(args.steps)
    ke, pe, e1 = chain.energies()
    drift = abs(e1 - e0) / max(e0, 1e-12)
    out = {
        "n_masses": args.n,
        "mode": args.mode,
        "omega_numeric": float(chain.omegas[args.mode - 1]),
        "omega_analytic": chain.analytical_fixed_omega(args.mode),
        "initial_energy": e0,
        "final_energy": e1,
        "relative_energy_drift": drift,
        "kinetic": ke,
        "potential": pe,
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
