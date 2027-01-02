"""Federated Learning under Non-IID Client Drift: FedAvg, FedProx, SCAFFOLD (Partial Participation + SGD)."""
from __future__ import annotations

import numpy as np


def make_noniid_classification(
    n_samples: int = 3600,
    n_features: int = 16,
    n_classes: int = 5,
    n_clients: int = 10,
    alpha: float = 0.1,
    seed: int = 0,
) -> tuple[list[tuple[np.ndarray, np.ndarray]], np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Generate harder overlapping nonlinear/noisy 5-class problem with disjoint Dirichlet client shards."""
    rng = np.random.default_rng(seed)
    # Use a fixed data RNG independent of alpha so Centralized baseline is strictly invariant across alpha
    W_true = rng.normal(0.0, 1.0, size=(n_features, n_classes))
    b_true = rng.normal(0.0, 0.3, size=(n_classes,))
    X = rng.normal(0.0, 1.0, size=(n_samples, n_features))
    # Add mild quadratic interaction + higher logit noise to create realistic non-trivial boundary
    logits = X @ W_true + 0.35 * (X[:, :n_classes] ** 2 - 1.0) + b_true + rng.normal(0.0, 1.1, size=(n_samples, n_classes))
    y = np.argmax(logits, axis=1)

    n_tr = int(0.8 * n_samples)
    X_tr, y_tr = X[:n_tr], y[:n_tr]
    X_te, y_te = X[n_tr:], y[n_tr:]

    part_rng = np.random.default_rng(seed + 10007)
    client_indices: list[list[int]] = [[] for _ in range(n_clients)]
    for c in range(n_classes):
        idx_c = np.where(y_tr == c)[0]
        part_rng.shuffle(idx_c)
        props = part_rng.dirichlet(np.full(n_clients, max(alpha, 1e-3)))
        splits = (np.cumsum(props)[:-1] * len(idx_c)).astype(int)
        for k, chunk in enumerate(np.split(idx_c, splits)):
            client_indices[k].extend(chunk.tolist())

    # Guarantee disjoint non-empty shards by moving samples from largest client (never duplicating)
    for k in range(n_clients):
        while len(client_indices[k]) < 4:
            donor = max(range(n_clients), key=lambda j: len(client_indices[j]))
            client_indices[k].append(client_indices[donor].pop())

    clients = [(X_tr[np.array(idxs, dtype=int)], y_tr[np.array(idxs, dtype=int)]) for idxs in client_indices]
    return clients, X_tr, y_tr, X_te, y_te


def _softmax(logits: np.ndarray) -> np.ndarray:
    z = logits - np.max(logits, axis=1, keepdims=True)
    e = np.exp(z)
    return e / np.sum(e, axis=1, keepdims=True)


def _grad_ce(W: np.ndarray, b: np.ndarray, X: np.ndarray, y: np.ndarray, l2: float = 5e-4) -> tuple[np.ndarray, np.ndarray]:
    n = len(X)
    probs = _softmax(X @ W + b)
    probs[np.arange(n), y] -= 1.0
    probs /= n
    gW = X.T @ probs + l2 * W
    gb = np.sum(probs, axis=0)
    return gW, gb


def accuracy(W: np.ndarray, b: np.ndarray, X: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean(np.argmax(X @ W + b, axis=1) == y))


def run_federated(
    clients: list[tuple[np.ndarray, np.ndarray]],
    X_test: np.ndarray,
    y_test: np.ndarray,
    method: str = "fedavg",
    rounds: int = 40,
    local_steps: int = 10,
    lr: float = 0.12,
    mu: float = 0.05,
    participation_frac: float = 0.4,
    batch_size: int = 32,
    seed: int = 0,
) -> dict:
    """Run FedAvg, FedProx, SCAFFOLD (Option II with partial-participation invariant), or Centralized SGD."""
    if not clients or any(len(c[0]) == 0 or len(c[0]) != len(c[1]) for c in clients):
        raise ValueError("All clients must be non-empty with matching X and y lengths")
    if len(X_test) == 0 or len(X_test) != len(y_test):
        raise ValueError("Test set must be non-empty with matching X and y lengths")
    if not (0.0 < participation_frac <= 1.0):
        raise ValueError("participation_frac must be in (0, 1]")

    K = len(clients)
    d = clients[0][0].shape[1]
    C = int(max(int(np.max(y_test)), max(int(np.max(c[1])) for c in clients)) + 1)
    n_params = d * C + C
    rng = np.random.default_rng(seed + 4242)

    W = np.zeros((d, C), dtype=np.float64)
    b = np.zeros((C,), dtype=np.float64)

    sizes = np.array([len(c[0]) for c in clients], dtype=np.float64)
    total_n = float(np.sum(sizes))
    global_weights = sizes / total_n  # p_k = n_k / N_total

    c_global_W = np.zeros_like(W)
    c_global_b = np.zeros_like(b)
    c_local_W = [np.zeros_like(W) for _ in range(K)]
    c_local_b = [np.zeros_like(b) for _ in range(K)]

    acc_hist = []
    drift_hist = []
    comm_floats = 0

    if method == "centralized":
        X_all = np.vstack([c[0] for c in clients])
        y_all = np.concatenate([c[1] for c in clients])
        n_all = len(X_all)
        for _ in range(rounds):
            for _ in range(local_steps):
                idx = rng.integers(0, n_all, size=min(batch_size * max(1, int(round(K * participation_frac))), n_all))
                gW, gb = _grad_ce(W, b, X_all[idx], y_all[idx])
                W -= lr * gW
                b -= lr * gb
            acc_hist.append(accuracy(W, b, X_test, y_test))
            drift_hist.append(0.0)
        return {
            "acc_history": acc_hist,
            "final_acc": acc_hist[-1],
            "drift_mean": 0.0,
            "comm_floats": 0,
        }

    m = max(1, min(K, int(round(K * participation_frac))))
    for _ in range(rounds):
        selected = rng.choice(K, size=m, replace=False) if m < K else np.arange(K)
        W_glob, b_glob = W.copy(), b.copy()
        sel_sizes = sizes[selected]
        sel_weights = sel_sizes / np.sum(sel_sizes)

        W_new = np.zeros_like(W)
        b_new = np.zeros_like(b)
        dc_W_sum = np.zeros_like(W)
        dc_b_sum = np.zeros_like(b)
        drifts = []

        for idx_pos, k in enumerate(selected):
            Xk, yk = clients[k]
            nk = len(Xk)
            Wk, bk = W_glob.copy(), b_glob.copy()
            for _ in range(local_steps):
                if batch_size < nk:
                    bidx = rng.integers(0, nk, size=batch_size)
                    Xb, yb = Xk[bidx], yk[bidx]
                else:
                    Xb, yb = Xk, yk
                gW, gb = _grad_ce(Wk, bk, Xb, yb)
                if method == "fedprox":
                    gW = gW + mu * (Wk - W_glob)
                    gb = gb + mu * (bk - b_glob)
                elif method == "scaffold":
                    gW = gW - c_local_W[k] + c_global_W
                    gb = gb - c_local_b[k] + c_global_b
                elif method != "fedavg":
                    raise ValueError(f"Unknown method: {method}")
                Wk -= lr * gW
                bk -= lr * gb

            drifts.append(float(np.linalg.norm(Wk - W_glob)))
            W_new += sel_weights[idx_pos] * Wk
            b_new += sel_weights[idx_pos] * bk

            if method == "scaffold":
                # Karimireddy et al. (2020) Option II + partial-participation invariant c_g = sum_k p_k c_k
                c_plus_W = c_local_W[k] - c_global_W + (W_glob - Wk) / (local_steps * lr)
                c_plus_b = c_local_b[k] - c_global_b + (b_glob - bk) / (local_steps * lr)
                dc_W_sum += global_weights[k] * (c_plus_W - c_local_W[k])
                dc_b_sum += global_weights[k] * (c_plus_b - c_local_b[k])
                c_local_W[k] = c_plus_W
                c_local_b[k] = c_plus_b

        W, b = W_new, b_new
        if method == "scaffold":
            c_global_W += dc_W_sum
            c_global_b += dc_b_sum
            comm_floats += m * 4 * n_params  # 2x uplink + 2x downlink (model + control variate)
        else:
            comm_floats += m * 2 * n_params  # 1x uplink + 1x downlink

        acc_hist.append(accuracy(W, b, X_test, y_test))
        drift_hist.append(float(np.mean(drifts)))

    return {
        "acc_history": acc_hist,
        "final_acc": acc_hist[-1],
        "drift_mean": float(np.mean(drift_hist)),
        "comm_floats": int(comm_floats),
    }
