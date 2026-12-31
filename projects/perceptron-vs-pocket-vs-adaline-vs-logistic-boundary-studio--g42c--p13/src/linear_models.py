import numpy as np


def _prep(X: np.ndarray, y: np.ndarray):
    X = np.asarray(X, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    if X.ndim != 2 or y.ndim != 1 or len(X) != len(y) or len(X) == 0:
        raise ValueError("Invalid X/y shapes")
    if not np.all(np.isfinite(X)) or not np.all(np.isfinite(y)):
        raise ValueError("Inputs must be finite")
    Xb = np.column_stack([X, np.ones(len(X))])
    return Xb, y


def fit_perceptron(X: np.ndarray, y: np.ndarray, epochs: int = 80, lr: float = 0.2) -> np.ndarray:
    """Rosenblatt Perceptron (y in {-1, +1})."""
    Xb, y = _prep(X, y)
    w = np.zeros(Xb.shape[1])
    for _ in range(epochs):
        errs = 0
        for xi, yi in zip(Xb, y):
            if yi * float(w @ xi) <= 0.0:
                w += lr * yi * xi
                errs += 1
        if errs == 0:
            break
    return w


def fit_pocket(X: np.ndarray, y: np.ndarray, epochs: int = 80, lr: float = 0.2) -> np.ndarray:
    """Gallant Pocket algorithm retaining lowest training-error weights."""
    Xb, y = _prep(X, y)
    w = np.zeros(Xb.shape[1])
    best_w = w.copy()
    best_err = len(y) + 1
    for _ in range(epochs):
        for xi, yi in zip(Xb, y):
            if yi * float(w @ xi) <= 0.0:
                w += lr * yi * xi
                err = int(np.sum((Xb @ w) * y <= 0.0))
                if err < best_err:
                    best_err = err
                    best_w = w.copy()
        if best_err == 0:
            break
    return best_w


def fit_adaline(X: np.ndarray, y: np.ndarray, epochs: int = 200, lr: float = 0.05) -> np.ndarray:
    """Batch Adaline (MSE gradient descent on linear activation)."""
    Xb, y = _prep(X, y)
    w = np.zeros(Xb.shape[1])
    n = len(y)
    for _ in range(epochs):
        grad = (Xb.T @ (Xb @ w - y)) / n
        w -= lr * grad
    return w


def fit_logistic(X: np.ndarray, y: np.ndarray, epochs: int = 300, lr: float = 0.3, l2: float = 1e-3) -> np.ndarray:
    """L2-regularized Logistic Regression (y in {-1, +1})."""
    Xb, y = _prep(X, y)
    w = np.zeros(Xb.shape[1])
    n = len(y)
    for _ in range(epochs):
        z = np.clip(y * (Xb @ w), -30.0, 30.0)
        sig = 1.0 / (1.0 + np.exp(z))
        reg = l2 * w
        reg[-1] = 0.0
        grad = -(Xb.T @ (y * sig)) / n + reg
        w -= lr * grad
    return w


def predict_linear(w: np.ndarray, X: np.ndarray) -> np.ndarray:
    X = np.asarray(X, dtype=np.float64)
    Xb = np.column_stack([X, np.ones(len(X))])
    return np.where(Xb @ w >= 0.0, 1, -1)
