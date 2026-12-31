import numpy as np


def _impurity(y: np.ndarray, criterion: str) -> float:
    n = len(y)
    if n == 0:
        return 0.0
    _, counts = np.unique(y, return_counts=True)
    probs = counts / n
    if criterion == "gini":
        return float(1.0 - np.sum(probs * probs))
    if criterion == "entropy":
        nz = probs[probs > 0.0]
        return float(-np.sum(nz * np.log2(nz)))
    raise ValueError(f"Unknown criterion: {criterion}")


class CARTNode:
    def __init__(self, pred: int, feature: int | None = None, threshold: float | None = None, left=None, right=None):
        self.pred = pred
        self.feature = feature
        self.threshold = threshold
        self.left = left
        self.right = right


class CARTClassifier:
    def __init__(self, max_depth: int = 4, min_samples_split: int = 2, criterion: str = "gini"):
        if criterion not in ("gini", "entropy"):
            raise ValueError("criterion must be 'gini' or 'entropy'")
        if isinstance(max_depth, bool) or not isinstance(max_depth, int) or max_depth < 0:
            raise ValueError("max_depth must be an int >= 0")
        if isinstance(min_samples_split, bool) or not isinstance(min_samples_split, int) or min_samples_split < 2:
            raise ValueError("min_samples_split must be an int >= 2")
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.criterion = criterion
        self.root: CARTNode | None = None
        self.n_features_: int = 0

    def fit(self, X: np.ndarray, y: np.ndarray):
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=int)
        if X.ndim != 2 or y.ndim != 1 or len(X) != len(y) or len(X) == 0:
            raise ValueError("X must be non-empty 2D and y must be 1D of equal length")
        if not np.all(np.isfinite(X)):
            raise ValueError("X must contain only finite values (no NaN/Inf)")
        self.n_features_ = X.shape[1]
        self.root = self._build(X, y, 0)
        return self

    def _build(self, X: np.ndarray, y: np.ndarray, depth: int) -> CARTNode:
        vals, cnts = np.unique(y, return_counts=True)
        pred = int(vals[int(np.argmax(cnts))])
        if depth >= self.max_depth or len(y) < self.min_samples_split or len(vals) == 1:
            return CARTNode(pred=pred)
        base_imp = _impurity(y, self.criterion)
        best_gain, best_f, best_t = 0.0, None, None
        n, d = X.shape
        for f in range(d):
            order = np.argsort(X[:, f], kind="mergesort")
            xs, ys = X[order, f], y[order]
            for i in range(1, n):
                if xs[i] == xs[i - 1]:
                    continue
                thr = 0.5 * (xs[i - 1] + xs[i])
                gain = base_imp - (i / n) * _impurity(ys[:i], self.criterion) - ((n - i) / n) * _impurity(ys[i:], self.criterion)
                if gain > best_gain:
                    best_gain, best_f, best_t = gain, f, float(thr)
        if best_f is None or best_gain <= 1e-12:
            return CARTNode(pred=pred)
        left_mask = X[:, best_f] <= best_t
        return CARTNode(
            pred=pred,
            feature=best_f,
            threshold=best_t,
            left=self._build(X[left_mask], y[left_mask], depth + 1),
            right=self._build(X[~left_mask], y[~left_mask], depth + 1),
        )

    def predict(self, X: np.ndarray) -> np.ndarray:
        if self.root is None:
            raise RuntimeError("Model not fitted")
        X = np.asarray(X, dtype=np.float64)
        if X.ndim != 2 or X.shape[1] != self.n_features_:
            raise ValueError(f"X must be 2D with {self.n_features_} features")
        if not np.all(np.isfinite(X)):
            raise ValueError("X must contain only finite values (no NaN/Inf)")
        out = np.empty(len(X), dtype=int)
        for i, row in enumerate(X):
            node = self.root
            while node.feature is not None:
                node = node.left if row[node.feature] <= node.threshold else node.right
            out[i] = node.pred
        return out
