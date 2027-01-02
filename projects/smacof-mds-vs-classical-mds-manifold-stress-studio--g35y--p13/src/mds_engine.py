"""Classical MDS vs SMACOF Stress-Majorization MDS 2D Embedding Engine (V2 hardened)."""
from __future__ import annotations
import argparse
import json
import math
from typing import Tuple
import numpy as np


def _validate_dist_matrix(D: np.ndarray) -> np.ndarray:
    D = np.asarray(D, dtype=np.float64)
    if D.ndim != 2 or D.shape[0] != D.shape[1] or D.shape[0] < 2:
        raise ValueError(f"Distance matrix D must be 2D square with n >= 2, got {D.shape}")
    return D


def pairwise_distances(X: np.ndarray) -> np.ndarray:
    diff = X[:, None, :] - X[None, :, :]
    return np.sqrt(np.maximum(np.sum(diff * diff, axis=-1), 0.0))


def kruskal_stress1(D: np.ndarray, Z: np.ndarray) -> float:
    D = _validate_dist_matrix(D)
    Dz = pairwise_distances(Z)
    den = float(np.sum(D ** 2))
    if den <= 1e-15:
        return 0.0
    num = float(np.sum((D - Dz) ** 2))
    return math.sqrt(num / den)


def classical_mds(D: np.ndarray, n_components: int = 2) -> np.ndarray:
    D = _validate_dist_matrix(D)
    n = D.shape[0]
    D2 = D ** 2
    J = np.eye(n) - np.ones((n, n)) / n
    B = -0.5 * (J @ D2 @ J)
    vals, vecs = np.linalg.eigh(B)
    idx = np.argsort(vals)[::-1][:n_components]
    pos_vals = np.maximum(vals[idx], 0.0)
    return vecs[:, idx] * np.sqrt(pos_vals)


def smacof_mds(D: np.ndarray, n_components: int = 2, max_iter: int = 120, tol: float = 1e-6, seed: int = 42) -> Tuple[np.ndarray, list]:
    D = _validate_dist_matrix(D)
    n = D.shape[0]
    if float(np.sum(D ** 2)) <= 1e-15:
        return np.zeros((n, n_components), dtype=np.float64), [0.0]
    rng = np.random.default_rng(seed)
    Z = rng.standard_normal((n, n_components))
    history = [kruskal_stress1(D, Z)]
    for _ in range(max_iter):
        Dz = pairwise_distances(Z)
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = np.where(Dz > 1e-12, -D / Dz, 0.0)
        np.fill_diagonal(ratio, 0.0)
        B = ratio
        np.fill_diagonal(B, -np.sum(ratio, axis=1))
        Z = (B @ Z) / n
        st = kruskal_stress1(D, Z)
        history.append(st)
        if len(history) >= 2 and abs(history[-2] - history[-1]) < tol:
            break
    return Z, history


def make_swiss_roll_3d(n: int = 48, seed: int = 7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.linspace(1.5 * np.pi, 4.5 * np.pi, n)
    h = rng.uniform(-3.0, 3.0, n)
    return np.column_stack([t * np.cos(t), h, t * np.sin(t)])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="SMACOF vs Classical MDS Engine")
    ap.add_argument("--n", type=int, default=40)
    args = ap.parse_args()
    X = make_swiss_roll_3d(args.n)
    D = pairwise_distances(X)
    Zc = classical_mds(D)
    Zs, hist = smacof_mds(D)
    print(json.dumps({
        "n": args.n,
        "classical_stress1": round(kruskal_stress1(D, Zc), 5),
        "smacof_stress1": round(hist[-1], 5),
        "smacof_iters": len(hist) - 1,
    }))
