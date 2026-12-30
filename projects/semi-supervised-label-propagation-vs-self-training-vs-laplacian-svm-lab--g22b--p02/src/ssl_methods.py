"""Semi-Supervised Learning V2: Label Prop, Label Spreading, Laplacian SVM/RLS, RBF Self-Training, k-NN."""
import numpy as np

def make_dataset(name: str, n: int = 240, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    n2 = n // 2
    if name == "moons":
        t1 = rng.uniform(0, np.pi, n2)
        t2 = rng.uniform(0, np.pi, n - n2)
        X1 = np.c_[np.cos(t1), np.sin(t1)]
        X2 = np.c_[1.0 - np.cos(t2), 0.5 - np.sin(t2)]
        X = np.vstack([X1, X2]) + rng.normal(0, 0.08, size=(n, 2))
        y = np.r_[np.zeros(n2, dtype=int), np.ones(n - n2, dtype=int)]
    elif name == "circles":
        t = rng.uniform(0, 2 * np.pi, n2)
        X1 = 0.5 * np.c_[np.cos(t), np.sin(t)]
        t2 = rng.uniform(0, 2 * np.pi, n - n2)
        X2 = 1.0 * np.c_[np.cos(t2), np.sin(t2)]
        X = np.vstack([X1, X2]) + rng.normal(0, 0.07, size=(n, 2))
        y = np.r_[np.zeros(n2, dtype=int), np.ones(n - n2, dtype=int)]
    elif name == "blobs":
        X1 = rng.normal([-0.8, 0.0], 0.55, size=(n2, 2))
        X2 = rng.normal([0.8, 0.0], 0.55, size=(n - n2, 2))
        X = np.vstack([X1, X2])
        y = np.r_[np.zeros(n2, dtype=int), np.ones(n - n2, dtype=int)]
    else:
        raise ValueError(name)
    perm = rng.permutation(n)
    return X[perm], y[perm]

def rbf_kernel(X: np.ndarray, gamma: float = 15.0) -> np.ndarray:
    sq = np.sum((X[:, None, :] - X[None, :, :]) ** 2, axis=2)
    return np.exp(-gamma * sq)

def _knn_fallback(X: np.ndarray, labeled_mask: np.ndarray, y_obs: np.ndarray, isolated: np.ndarray) -> np.ndarray:
    out = np.zeros(int(np.sum(isolated)), dtype=int)
    lab_idx = np.where(labeled_mask)[0]
    for k, idx in enumerate(np.where(isolated)[0]):
        d = np.sum((X[lab_idx] - X[idx]) ** 2, axis=1)
        out[k] = y_obs[lab_idx[int(np.argmin(d))]]
    return out

def label_propagation(X: np.ndarray, y_obs: np.ndarray, labeled_mask: np.ndarray, gamma: float = 15.0, max_iter: int = 80) -> np.ndarray:
    W = rbf_kernel(X, gamma)
    np.fill_diagonal(W, 0.0)
    deg = W.sum(axis=1)
    P = W / np.maximum(deg[:, None], 1e-12)
    classes = np.unique(y_obs[labeled_mask])
    n_c = int(np.max(classes)) + 1
    Y = np.zeros((len(X), n_c))
    for i in np.where(labeled_mask)[0]:
        Y[i, y_obs[i]] = 1.0
    F = Y.copy()
    for _ in range(max_iter):
        F_next = P @ F
        F_next[labeled_mask] = Y[labeled_mask]
        if np.max(np.abs(F_next - F)) < 1e-5:
            break
        F = F_next
    pred = np.argmax(F, axis=1)
    isolated = (~labeled_mask) & (F.sum(axis=1) <= 1e-12)
    if np.any(isolated):
        pred[isolated] = _knn_fallback(X, labeled_mask, y_obs, isolated)
    return pred

def label_spreading(X: np.ndarray, y_obs: np.ndarray, labeled_mask: np.ndarray, gamma: float = 15.0, alpha: float = 0.85, max_iter: int = 80) -> np.ndarray:
    W = rbf_kernel(X, gamma)
    np.fill_diagonal(W, 0.0)
    d = W.sum(axis=1)
    d_inv_sqrt = 1.0 / np.sqrt(np.maximum(d, 1e-12))
    S = (d_inv_sqrt[:, None] * W) * d_inv_sqrt[None, :]
    n_c = int(np.max(y_obs[labeled_mask])) + 1
    Y = np.zeros((len(X), n_c))
    for i in np.where(labeled_mask)[0]:
        Y[i, y_obs[i]] = 1.0
    F = Y.copy()
    for _ in range(max_iter):
        F_next = alpha * (S @ F) + (1.0 - alpha) * Y
        if np.max(np.abs(F_next - F)) < 1e-5:
            break
        F = F_next
    pred = np.argmax(F, axis=1)
    isolated = (~labeled_mask) & (F.sum(axis=1) <= 1e-12)
    if np.any(isolated):
        pred[isolated] = _knn_fallback(X, labeled_mask, y_obs, isolated)
    return pred

def laplacian_svm(X: np.ndarray, y_obs: np.ndarray, labeled_mask: np.ndarray, gamma: float = 15.0, lam_a: float = 1e-2, lam_i: float = 1.0) -> np.ndarray:
    """Manifold-regularized LapRLS/LapSVM (Belkin et al. 2006) in closed form with RBF kernel + graph Laplacian."""
    n = len(X)
    K = rbf_kernel(X, gamma)
    W = K.copy()
    np.fill_diagonal(W, 0.0)
    L = np.diag(W.sum(axis=1)) - W
    J = np.diag(labeled_mask.astype(float))
    l = max(float(np.sum(labeled_mask)), 1.0)
    y_signed = np.where(y_obs == 1, 1.0, -1.0) * labeled_mask.astype(float)
    # Solve ((J K + l*lam_a I + (l*lam_i / n^2) L K) alpha = y)
    A = J @ K + (l * lam_a) * np.eye(n) + (l * lam_i / max(n * n, 1)) * (L @ K)
    alpha = np.linalg.solve(A + 1e-8 * np.eye(n), y_signed)
    scores = K @ alpha
    return (scores >= 0.0).astype(int)

def self_training_rbf(X: np.ndarray, y_obs: np.ndarray, labeled_mask: np.ndarray, gamma: float = 15.0, lam: float = 0.05, conf_thresh: float = 0.72, rounds: int = 5) -> np.ndarray:
    """RBF Kernel Logistic / Ridge Self-Training (fair nonlinear base learner for manifolds)."""
    K = rbf_kernel(X, gamma)
    n = len(X)
    lab = labeled_mask.copy()
    y_cur = y_obs.copy()
    for _ in range(rounds):
        idx = np.where(lab)[0]
        y_signed = np.where(y_cur[idx] == 1, 1.0, -1.0)
        K_ll = K[np.ix_(idx, idx)]
        alpha = np.linalg.solve(K_ll + lam * np.eye(len(idx)), y_signed)
        scores = K[:, idx] @ alpha
        probs = 1.0 / (1.0 + np.exp(-np.clip(3.0 * scores, -20, 20)))
        conf = np.maximum(probs, 1.0 - probs)
        unl = ~lab
        take = unl & (conf >= conf_thresh)
        if not np.any(take):
            break
        y_cur[take] = (probs[take] >= 0.5).astype(int)
        lab[take] = True
    idx = np.where(lab)[0]
    y_signed = np.where(y_cur[idx] == 1, 1.0, -1.0)
    alpha = np.linalg.solve(K[np.ix_(idx, idx)] + lam * np.eye(len(idx)), y_signed)
    return ((K[:, idx] @ alpha) >= 0.0).astype(int)

def supervised_knn(X: np.ndarray, y_obs: np.ndarray, labeled_mask: np.ndarray, k: int = 3) -> np.ndarray:
    lab_idx = np.where(labeled_mask)[0]
    X_l, y_l = X[lab_idx], y_obs[lab_idx]
    sq = np.sum((X[:, None, :] - X_l[None, :, :]) ** 2, axis=2)
    kk = min(k, len(lab_idx))
    nn = np.argsort(sq, axis=1)[:, :kk]
    votes = np.mean(y_l[nn], axis=1)
    return (votes >= 0.5).astype(int)
