import numpy as np


def _prep(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    X = np.asarray(X, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    if X.ndim != 2 or X.shape[0] < 1:
        raise ValueError("X must be non-empty 2D array")
    if y.ndim != 1 or y.shape[0] != X.shape[0]:
        raise ValueError("y length must match X")
    if not (np.all(np.isfinite(X)) and np.all(np.isfinite(y))):
        raise ValueError("X and y must be finite")
    if not set(np.unique(y).tolist()).issubset({-1.0, 1.0}):
        raise ValueError("y labels must be in {-1, +1}")
    Xb = np.hstack([X, np.ones((X.shape[0], 1))])
    return Xb, y


def fit_perceptron(X: np.ndarray, y: np.ndarray, epochs: int = 100, lr: float = 0.1) -> np.ndarray:
    Xb, y = _prep(X, y)
    w = np.zeros(Xb.shape[1])
    for _ in range(epochs):
        errors = 0
        for xi, yi in zip(Xb, y):
            if yi * float(w @ xi) <= 0.0:
                w += lr * yi * xi
                errors += 1
        if errors == 0:
            break
    return w


def fit_pocket(X: np.ndarray, y: np.ndarray, epochs: int = 100, lr: float = 0.1) -> np.ndarray:
    Xb, y = _prep(X, y)
    w = np.zeros(Xb.shape[1])
    best_w = w.copy()
    best_err = Xb.shape[0] + 1
    for _ in range(epochs):
        for xi, yi in zip(Xb, y):
            if yi * float(w @ xi) <= 0.0:
                w += lr * yi * xi
                err = int(np.sum((Xb @ w) * y <= 0.0))
                if err < best_err:
                    best_err = err
                    best_w = w.copy()
    return best_w


def fit_adaline(X: np.ndarray, y: np.ndarray, epochs: int = 200, lr: float = 0.05) -> np.ndarray:
    Xb, y = _prep(X, y)
    # Spectral step-size guard prevents LMS divergence on unscaled feature ranges
    max_eig = float(np.linalg.norm((Xb.T @ Xb) / float(len(y)), 2))
    safe_lr = min(lr, 0.9 / max(max_eig, 1e-9))
    w = np.zeros(Xb.shape[1])
    for _ in range(epochs):
        pred = Xb @ w
        grad = (Xb.T @ (pred - y)) / float(len(y))
        w -= safe_lr * grad
    return w


def fit_logistic(X: np.ndarray, y: np.ndarray, epochs: int = 300, lr: float = 0.2, l2: float = 1e-3) -> np.ndarray:
    Xb, y = _prep(X, y)
    w = np.zeros(Xb.shape[1])
    for _ in range(epochs):
        margins = np.clip(-y * (Xb @ w), -40.0, 40.0)
        probs = 1.0 / (1.0 + np.exp(-margins))
        grad = -(Xb.T @ (y * probs)) / float(len(y)) + l2 * w
        w -= lr * grad
    return w


def predict_linear(X: np.ndarray, w: np.ndarray) -> np.ndarray:
    X = np.asarray(X, dtype=np.float64)
    w = np.asarray(w, dtype=np.float64)
    if X.ndim != 2 or not np.all(np.isfinite(X)):
        raise ValueError("X must be a finite 2D array")
    if w.ndim != 1 or w.shape[0] != X.shape[1] + 1:
        raise ValueError("w length must equal X.shape[1] + 1")
    Xb = np.hstack([X, np.ones((X.shape[0], 1))])
    return np.where(Xb @ w >= 0.0, 1.0, -1.0)
