"""2D Lattice Boltzmann Method (D2Q9 BGK) Karman Vortex Street fluid solver."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np

# D2Q9 lattice velocities (cx, cy) and weights
CX = np.array([0, 1, 0, -1, 0, 1, -1, -1, 1], dtype=np.int32)
CY = np.array([0, 0, 1, 0, -1, 1, 1, -1, -1], dtype=np.int32)
W = np.array(
    [4 / 9, 1 / 9, 1 / 9, 1 / 9, 1 / 9, 1 / 36, 1 / 36, 1 / 36, 1 / 36],
    dtype=np.float64,
)
OPP = np.array([0, 3, 4, 1, 2, 7, 8, 5, 6], dtype=np.int32)


@dataclass
class LBMConfig:
    nx: int = 120
    ny: int = 48
    u0: float = 0.08
    reynolds: float = 120.0
    cyl_x: float = 30.0
    cyl_y: float = 24.0
    cyl_r: float = 5.0
    periodic_only: bool = False

    @property
    def nu(self) -> float:
        diameter = max(2.0 * self.cyl_r, 1.0)
        return max(min(self.u0, 0.2) * diameter / max(self.reynolds, 1.0), 2e-3)

    @property
    def tau(self) -> float:
        return 3.0 * self.nu + 0.5


class D2Q9Solver:
    """Single-relaxation-time (BGK) D2Q9 Lattice Boltzmann fluid simulator."""

    def __init__(self, cfg: LBMConfig | None = None):
        self.cfg = cfg or LBMConfig()
        self.nx = self.cfg.nx
        self.ny = self.cfg.ny
        self.step_count = 0

        yy, xx = np.mgrid[0 : self.ny, 0 : self.nx]
        if self.cfg.periodic_only:
            self.obstacle = np.zeros((self.ny, self.nx), dtype=bool)
        else:
            self.obstacle = (
                (xx - self.cfg.cyl_x) ** 2 + (yy - self.cfg.cyl_y) ** 2
            ) <= (self.cfg.cyl_r ** 2)

        self.rho = np.ones((self.ny, self.nx), dtype=np.float64)
        self.ux = np.full((self.ny, self.nx), self.cfg.u0, dtype=np.float64)
        # Small asymmetric perturbation to trigger Karman vortex shedding naturally
        self.uy = 1e-4 * np.sin(2.0 * math.pi * yy / max(self.ny, 1))
        self.ux[self.obstacle] = 0.0
        self.uy[self.obstacle] = 0.0
        self.f = self._equilibrium(self.rho, self.ux, self.uy)

    @staticmethod
    def _equilibrium(rho: np.ndarray, ux: np.ndarray, uy: np.ndarray) -> np.ndarray:
        feq = np.empty((9, rho.shape[0], rho.shape[1]), dtype=np.float64)
        u2 = ux * ux + uy * uy
        for i in range(9):
            cu = CX[i] * ux + CY[i] * uy
            feq[i] = W[i] * rho * (1.0 + 3.0 * cu + 4.5 * cu * cu - 1.5 * u2)
        return feq

    def step(self) -> Dict[str, float]:
        tau = self.cfg.tau
        omega = 1.0 / tau

        # 1. Macroscopic variables
        rho = np.sum(self.f, axis=0)
        ux = np.sum(self.f * CX[:, None, None], axis=0) / np.maximum(rho, 1e-12)
        uy = np.sum(self.f * CY[:, None, None], axis=0) / np.maximum(rho, 1e-12)

        if not self.cfg.periodic_only:
            # Zou-He velocity inlet at x = 0
            u0 = self.cfg.u0
            ux[:, 0] = u0
            uy[:, 0] = 0.0
            rho[:, 0] = (
                self.f[0, :, 0]
                + self.f[2, :, 0]
                + self.f[4, :, 0]
                + 2.0 * (self.f[3, :, 0] + self.f[6, :, 0] + self.f[7, :, 0])
            ) / max(1.0 - u0, 1e-6)
            self.f[1, :, 0] = self.f[3, :, 0] + (2.0 / 3.0) * rho[:, 0] * u0
            self.f[5, :, 0] = (
                self.f[7, :, 0]
                - 0.5 * (self.f[2, :, 0] - self.f[4, :, 0])
                + (1.0 / 6.0) * rho[:, 0] * u0
            )
            self.f[8, :, 0] = (
                self.f[6, :, 0]
                + 0.5 * (self.f[2, :, 0] - self.f[4, :, 0])
                + (1.0 / 6.0) * rho[:, 0] * u0
            )

        ux[self.obstacle] = 0.0
        uy[self.obstacle] = 0.0

        # 2. BGK Collision
        feq = self._equilibrium(rho, ux, uy)
        f_post = self.f - omega * (self.f - feq)

        # 3. Half-way bounce-back on obstacle nodes (preserve pre-collision reflection)
        if np.any(self.obstacle):
            for i in range(9):
                f_post[i, self.obstacle] = self.f[OPP[i], self.obstacle]

        # 4. Streaming
        f_next = np.empty_like(f_post)
        for i in range(9):
            f_next[i] = np.roll(np.roll(f_post[i], int(CX[i]), axis=1), int(CY[i]), axis=0)

        if not self.cfg.periodic_only:
            # Zero-gradient open outlet at x = nx - 1
            f_next[3, :, -1] = f_next[3, :, -2]
            f_next[6, :, -1] = f_next[6, :, -2]
            f_next[7, :, -1] = f_next[7, :, -2]

        self.f = f_next
        self.rho = np.sum(self.f, axis=0)
        self.ux = np.sum(self.f * CX[:, None, None], axis=0) / np.maximum(self.rho, 1e-12)
        self.uy = np.sum(self.f * CY[:, None, None], axis=0) / np.maximum(self.rho, 1e-12)
        self.ux[self.obstacle] = 0.0
        self.uy[self.obstacle] = 0.0
        self.step_count += 1

        vort = self.vorticity()
        return {
            "step": float(self.step_count),
            "total_mass": float(np.sum(self.rho)),
            "max_speed": float(np.max(np.hypot(self.ux, self.uy))),
            "max_vorticity": float(np.max(np.abs(vort))),
        }

    def vorticity(self) -> np.ndarray:
        """Compute discrete curl d(uy)/dx - d(ux)/dy."""
        duy_dx = 0.5 * (np.roll(self.uy, -1, axis=1) - np.roll(self.uy, 1, axis=1))
        dux_dy = 0.5 * (np.roll(self.ux, -1, axis=0) - np.roll(self.ux, 1, axis=0))
        curl = duy_dx - dux_dy
        curl[self.obstacle] = 0.0
        return curl

    def run(self, steps: int) -> List[Dict[str, float]]:
        return [self.step() for _ in range(steps)]
