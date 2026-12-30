"""GNN message-passing oversmoothing simulator: GCN vs GAT vs GraphSAGE on Stochastic Block Model graphs."""
from __future__ import annotations
from typing import Dict, Tuple
import numpy as np


def generate_sbm(n_per_class: int = 40, p_in: float = 0.18, p_out: float = 0.03, feat_dim: int = 8, seed: int = 0):
    rng = np.random.default_rng(seed)
    n = 2 * n_per_class
    y = np.array([0] * n_per_class + [1] * n_per_class)
    A = np.zeros((n, n), dtype=float)
    for i in range(n):
        for j in range(i + 1, n):
            p = p_in if y[i] == y[j] else p_out
            if rng.random() < p:
                A[i, j] = A[j, i] = 1.0
    # Noisy node features with class signal
    mu = np.zeros((2, feat_dim))
    mu[0, 0] = 0.9
    mu[1, 0] = -0.9
    X = mu[y] + rng.normal(0.0, 1.1, size=(n, feat_dim))
    return A, X, y


def dirichlet_energy(A: np.ndarray, H: np.ndarray) -> float:
    """Normalized Dirichlet energy: 0.5 * sum_{i,j} A_ij ||h_i - h_j||^2 / (sum A_ij * mean ||h||^2)."""
    deg = np.sum(A, axis=1)
    L = np.diag(deg) - A
    num = float(np.trace(H.T @ L @ H))
    denom = float(np.sum(A) * (np.mean(np.sum(H * H, axis=1)) + 1e-12))
    return num / (denom + 1e-12)


def _linear_probe_acc(H: np.ndarray, y: np.ndarray, train_mask: np.ndarray) -> float:
    # Closed-form ridge linear classifier on frozen GNN embeddings
    Xtr = np.column_stack([np.ones(np.sum(train_mask)), H[train_mask]])
    ytr = 2.0 * y[train_mask] - 1.0
    w = np.linalg.solve(Xtr.T @ Xtr + 1e-2 * np.eye(Xtr.shape[1]), Xtr.T @ ytr)
    Xte = np.column_stack([np.ones(np.sum(~train_mask)), H[~train_mask]])
    preds = (Xte @ w >= 0).astype(int)
    return float(np.mean(preds == y[~train_mask]))


def propagate_gcn(A: np.ndarray, X: np.ndarray, layers: int) -> np.ndarray:
    A_hat = A + np.eye(len(A))
    d_inv_sqrt = 1.0 / np.sqrt(np.maximum(np.sum(A_hat, axis=1), 1e-12))
    P = (d_inv_sqrt[:, None] * A_hat) * d_inv_sqrt[None, :]
    H = X.copy()
    for _ in range(layers):
        H = P @ H
    return H


def propagate_gat(A: np.ndarray, X: np.ndarray, layers: int, temp: float = 0.5) -> np.ndarray:
    """Cosine-similarity attention-weighted propagation (homophily-preserving edge weights)."""
    A_hat = A + np.eye(len(A))
    H = X.copy()
    for _ in range(layers):
        norms = np.linalg.norm(H, axis=1, keepdims=True) + 1e-12
        Hn = H / norms
        sim = (Hn @ Hn.T) / temp
        sim = np.where(A_hat > 0, sim, -1e9)
        sim -= np.max(sim, axis=1, keepdims=True)
        W = np.exp(sim) * (A_hat > 0)
        W /= np.sum(W, axis=1, keepdims=True) + 1e-12
        H = W @ H
    return H


def propagate_graphsage(A: np.ndarray, X: np.ndarray, layers: int, self_weight: float = 0.5) -> np.ndarray:
    """GraphSAGE mean-neighbor + explicit self-feature residual blend."""
    deg = np.sum(A, axis=1, keepdims=True)
    M = A / np.maximum(deg, 1.0)
    H = X.copy()
    for _ in range(layers):
        nbr = M @ H
        H = self_weight * H + (1.0 - self_weight) * nbr
    return H


def run_oversmoothing_benchmark(depths=(1, 2, 4, 8, 16), seed: int = 42) -> Dict[str, list]:
    A, X, y = generate_sbm(n_per_class=60, p_in=0.16, p_out=0.04, feat_dim=8, seed=seed)
    rng = np.random.default_rng(seed + 1)
    perm = rng.permutation(len(y))
    train_mask = np.zeros(len(y), dtype=bool)
    train_mask[perm[: len(y) // 2]] = True

    res = {}
    for name, fn in [("GCN", propagate_gcn), ("GAT", propagate_gat), ("GraphSAGE", propagate_graphsage)]:
        rows = []
        for L in depths:
            H = fn(A, X, L)
            rows.append({
                "layers": L,
                "dirichlet_energy": round(dirichlet_energy(A, H), 5),
                "test_acc": round(_linear_probe_acc(H, y, train_mask), 4),
            })
        res[name] = rows
    return res


if __name__ == "__main__":
    import json
    print(json.dumps(run_oversmoothing_benchmark(), indent=2))
