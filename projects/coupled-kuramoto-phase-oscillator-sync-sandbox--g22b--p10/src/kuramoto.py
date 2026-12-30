"""Kuramoto coupled phase oscillator model with RK4 & order parameter r(t)."""

from __future__ import annotations

import numpy as np


def order_parameter(theta: np.ndarray) -> tuple[float, float]:
    z = np.mean(np.exp(1j * theta))
    return float(np.abs(z)), float(np.angle(z))


def kuramoto_rhs(theta: np.ndarray, omega: np.ndarray, K: float) -> np.ndarray:
    r, psi = order_parameter(theta)
    return omega + K * r * np.sin(psi - theta)


def simulate_kuramoto(n: int = 80, K: float = 3.0, dt: float = 0.05, steps: int = 400, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    omega = rng.normal(0.0, 1.0, size=n)
    theta = rng.uniform(0.0, 2.0 * np.pi, size=n)
    rs = np.empty(steps, dtype=np.float64)
    for t in range(steps):
        rs[t], _ = order_parameter(theta)
        k1 = kuramoto_rhs(theta, omega, K)
        k2 = kuramoto_rhs(theta + 0.5 * dt * k1, omega, K)
        k3 = kuramoto_rhs(theta + 0.5 * dt * k2, omega, K)
        k4 = kuramoto_rhs(theta + dt * k3, omega, K)
        theta = (theta + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)) % (2.0 * np.pi)
    return theta, rs
