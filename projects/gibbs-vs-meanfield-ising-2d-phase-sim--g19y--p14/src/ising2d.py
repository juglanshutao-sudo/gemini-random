"""2D Ising Ferromagnet Phase Transition (V2): Metropolis vs Wolff Cluster vs Mean-Field Theory."""
from __future__ import annotations

import math
from collections import deque
import numpy as np

ONSAGER_TC = 2.0 / math.log(1.0 + math.sqrt(2.0))


def mean_field_magnetization(T: float, z: int = 4, iters: int = 200) -> float:
    if T <= 0.0:
        raise ValueError("Temperature T must be > 0")
    if T >= z:
        return 0.0
    m = 0.99
    for _ in range(iters):
        m = math.tanh((z * m) / T)
    return abs(m)


def metropolis_sweep(spins: np.ndarray, T: float, rng: np.random.Generator) -> None:
    if T <= 0.0:
        raise ValueError("Temperature T must be > 0")
    L = spins.shape[0]
    for _ in range(L * L):
        r = int(rng.integers(0, L))
        c = int(rng.integers(0, L))
        s = int(spins[r, c])
        nb = int(spins[(r - 1) % L, c]) + int(spins[(r + 1) % L, c]) + int(spins[r, (c - 1) % L]) + int(spins[r, (c + 1) % L])
        dE = 2.0 * s * nb
        if dE <= 0.0 or rng.random() < math.exp(-dE / T):
            spins[r, c] = -s


def wolff_step(spins: np.ndarray, T: float, rng: np.random.Generator) -> int:
    if T <= 0.0:
        raise ValueError("Temperature T must be > 0")
    L = spins.shape[0]
    p_add = 1.0 - math.exp(-2.0 / T)
    r0, c0 = int(rng.integers(0, L)), int(rng.integers(0, L))
    s0 = int(spins[r0, c0])
    visited = np.zeros((L, L), dtype=bool)
    visited[r0, c0] = True
    q = deque([(r0, c0)])
    cluster = [(r0, c0)]
    while q:
        r, c = q.popleft()
        for nr, nc in (((r - 1) % L, c), ((r + 1) % L, c), (r, (c - 1) % L), (r, (c + 1) % L)):
            if not visited[nr, nc] and spins[nr, nc] == s0 and rng.random() < p_add:
                visited[nr, nc] = True
                q.append((nr, nc))
                cluster.append((nr, nc))
    for r, c in cluster:
        spins[r, c] = -s0
    return len(cluster)


def simulate_wolff_magnetization(L: int, T: float, burn: int = 40, samples: int = 60, seed: int = 0) -> float:
    if L <= 0 or T <= 0.0 or burn < 0 or samples <= 0:
        raise ValueError("Invalid simulation parameters")
    rng = np.random.default_rng(seed)
    spins = np.ones((L, L), dtype=np.int8)
    for _ in range(burn):
        wolff_step(spins, T, rng)
    mags = []
    for _ in range(samples):
        wolff_step(spins, T, rng)
        mags.append(abs(float(np.mean(spins))))
    return float(np.mean(mags))


def simulate_metropolis_magnetization(L: int, T: float, burn: int = 40, samples: int = 60, seed: int = 0) -> float:
    if L <= 0 or T <= 0.0 or burn < 0 or samples <= 0:
        raise ValueError("Invalid simulation parameters")
    rng = np.random.default_rng(seed)
    spins = np.ones((L, L), dtype=np.int8)
    for _ in range(burn):
        metropolis_sweep(spins, T, rng)
    mags = []
    for _ in range(samples):
        metropolis_sweep(spins, T, rng)
        mags.append(abs(float(np.mean(spins))))
    return float(np.mean(mags))
