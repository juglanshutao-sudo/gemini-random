"""Federated Learning Client-Drift Lab: FedAvg vs FedProx vs SCAFFOLD vs Centralized SGD."""
import numpy as np


def make_federated_classification(n_clients=10, n_samples_per_client=120, d=12, n_classes=4, alpha=0.2, seed=0):
    """Generate synthetic multiclass logistic regression data partitioned across clients via Dirichlet(alpha)."""
    if n_clients < 2 or alpha <= 0:
        raise ValueError("n_clients must be >= 2 and alpha > 0")
    rng = np.random.default_rng(seed)
    W_true = rng.normal(0.0, 1.4, size=(d, n_classes))
    b_true = rng.normal(0.0, 0.3, size=(n_classes,))
    n_total = n_clients * n_samples_per_client
    X_all = rng.normal(0.0, 1.0, size=(n_total + 400, d))
    logits = X_all @ W_true + b_true + rng.normal(0.0, 0.4, size=(n_total + 400, n_classes))
    y_all = np.argmax(logits, axis=1)

    X_test, y_test = X_all[n_total:], y_all[n_total:]
    X_tr, y_tr = X_all[:n_total], y_all[:n_total]

    # Dirichlet non-IID label partition
    client_indices = [[] for _ in range(n_clients)]
    for c in range(n_classes):
        idx_c = np.where(y_tr == c)[0]
        rng.shuffle(idx_c)
        props = rng.dirichlet(np.full(n_clients, alpha))
        cuts = (np.cumsum(props)[:-1] * len(idx_c)).astype(int)
        splits = np.split(idx_c, cuts)
        for k, sp in enumerate(splits):
            client_indices[k].extend(sp.tolist())

    clients = []
    for k in range(n_clients):
        idxs = np.array(client_indices[k], dtype=int)
        if len(idxs) == 0:
            idxs = np.array([k % len(X_tr)], dtype=int)
        clients.append((X_tr[idxs], y_tr[idxs]))
    return clients, (X_test, y_test), d, n_classes


def _softmax(z):
    z = z - np.max(z, axis=1, keepdims=True)
    e = np.exp(z)
    return e / np.sum(e, axis=1, keepdims=True)


def _grad_ce(W, b, X, y, l2=1e-3):
    n = len(X)
    probs = _softmax(X @ W + b)
    probs[np.arange(n), y] -= 1.0
    probs /= n
    gW = X.T @ probs + l2 * W
    gb = np.sum(probs, axis=0)
    return gW, gb


def accuracy(W, b, X, y):
    preds = np.argmax(X @ W + b, axis=1)
    return float(np.mean(preds == y))


def run_federated(method, clients, test_data, d, n_classes, rounds=45, local_steps=10, lr=0.15, mu=0.2, seed=0):
    """Run FedAvg, FedProx, SCAFFOLD, or Centralized SGD and track accuracy & client drift per round."""
    if method not in ("FedAvg", "FedProx", "SCAFFOLD", "Centralized"):
        raise ValueError(f"Unknown method: {method}")
    if rounds < 1 or local_steps < 1 or lr <= 0 or mu < 0:
        raise ValueError("rounds>=1, local_steps>=1, lr>0, mu>=0 required")

    X_test, y_test = test_data
    K = len(clients)
    weights = np.array([len(c[0]) for c in clients], dtype=np.float64)
    weights /= np.sum(weights)

    W = np.zeros((d, n_classes), dtype=np.float64)
    b = np.zeros(n_classes, dtype=np.float64)

    # SCAFFOLD control variates
    c_gW = np.zeros_like(W)
    c_gb = np.zeros_like(b)
    c_iW = [np.zeros_like(W) for _ in range(K)]
    c_ib = [np.zeros_like(b) for _ in range(K)]

    if method == "Centralized":
        X_cat = np.vstack([c[0] for c in clients])
        y_cat = np.concatenate([c[1] for c in clients])

    acc_hist = []
    drift_hist = []
    for _ in range(rounds):
        if method == "Centralized":
            for _s in range(local_steps):
                gW, gb = _grad_ce(W, b, X_cat, y_cat)
                W -= lr * gW
                b -= lr * gb
            acc_hist.append(accuracy(W, b, X_test, y_test))
            drift_hist.append(0.0)
            continue

        new_W = np.zeros_like(W)
        new_b = np.zeros_like(b)
        drifts = []
        dc_W_sum = np.zeros_like(W)
        dc_b_sum = np.zeros_like(b)

        for k, (Xk, yk) in enumerate(clients):
            Wk = W.copy()
            bk = b.copy()
            for _s in range(local_steps):
                gW, gb = _grad_ce(Wk, bk, Xk, yk)
                if method == "FedProx":
                    gW = gW + mu * (Wk - W)
                    gb = gb + mu * (bk - b)
                elif method == "SCAFFOLD":
                    gW = gW - c_iW[k] + c_gW
                    gb = gb - c_ib[k] + c_gb
                Wk -= lr * gW
                bk -= lr * gb

            drifts.append(float(np.linalg.norm(Wk - W)))
            new_W += weights[k] * Wk
            new_b += weights[k] * bk

            if method == "SCAFFOLD":
                # Option II control variate update (Karimireddy et al. 2020)
                c_plus_W = c_iW[k] - c_gW + (W - Wk) / (local_steps * lr)
                c_plus_b = c_ib[k] - c_gb + (b - bk) / (local_steps * lr)
                dc_W_sum += weights[k] * (c_plus_W - c_iW[k])
                dc_b_sum += weights[k] * (c_plus_b - c_ib[k])
                c_iW[k] = c_plus_W
                c_ib[k] = c_plus_b

        W, b = new_W, new_b
        if method == "SCAFFOLD":
            c_gW += dc_W_sum
            c_gb += dc_b_sum

        acc_hist.append(accuracy(W, b, X_test, y_test))
        drift_hist.append(float(np.mean(drifts)))

    return {"acc": acc_hist, "drift": drift_hist, "final_acc": acc_hist[-1], "final_drift": drift_hist[-1]}
