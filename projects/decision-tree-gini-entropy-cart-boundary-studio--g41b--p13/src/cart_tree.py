import math
import numpy as np


def _impurity(y, criterion="gini"):
    n = len(y)
    if n == 0:
        return 0.0
    _, counts = np.unique(y, return_counts=True)
    probs = counts / n
    if criterion == "gini":
        return float(1.0 - np.sum(probs * probs))
    return float(-np.sum(probs * np.log2(probs + 1e-15)))


class CARTClassifier:
    def __init__(self, max_depth=4, min_samples_split=2, criterion="gini"):
        if criterion not in ("gini", "entropy"):
            raise ValueError("criterion must be 'gini' or 'entropy'")
        if isinstance(max_depth, bool) or not isinstance(max_depth, int) or max_depth < 0:
            raise ValueError("max_depth must be integer >= 0")
        if isinstance(min_samples_split, bool) or not isinstance(min_samples_split, int) or min_samples_split < 2:
            raise ValueError("min_samples_split must be integer >= 2")
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.criterion = criterion
        self.tree = None

    def fit(self, X, y):
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.int64)
        if X.ndim != 2 or len(X) != len(y) or len(X) == 0:
            raise ValueError("Invalid X/y shape")
        self.tree = self._build(X, y, 0)
        return self

    def _build(self, X, y, depth):
        vals, cnts = np.unique(y, return_counts=True)
        majority = int(vals[int(np.argmax(cnts))])
        if depth >= self.max_depth or len(vals) == 1 or len(y) < self.min_samples_split:
            return {"leaf": True, "label": majority}
        best_gain, best_feat, best_thr = -1.0, None, None
        base_imp = _impurity(y, self.criterion)
        n, d = X.shape
        for f in range(d):
            order = np.argsort(X[:, f])
            xs, ys = X[order, f], y[order]
            for i in range(1, n):
                if xs[i] == xs[i - 1]:
                    continue
                thr = 0.5 * (xs[i - 1] + xs[i])
                imp = (i * _impurity(ys[:i], self.criterion) + (n - i) * _impurity(ys[i:], self.criterion)) / n
                gain = base_imp - imp
                if gain > best_gain:
                    best_gain, best_feat, best_thr = gain, f, float(thr)
        if best_feat is None or best_gain <= 1e-12:
            return {"leaf": True, "label": majority}
        mask = X[:, best_feat] <= best_thr
        return {
            "leaf": False, "feat": best_feat, "thr": best_thr,
            "left": self._build(X[mask], y[mask], depth + 1),
            "right": self._build(X[~mask], y[~mask], depth + 1),
        }

    def predict(self, X):
        if self.tree is None:
            raise RuntimeError("Model not fitted")
        X = np.asarray(X, dtype=np.float64)
        out = []
        for row in X:
            node = self.tree
            while not node["leaf"]:
                node = node["left"] if row[node["feat"]] <= node["thr"] else node["right"]
            out.append(node["label"])
        return np.array(out, dtype=np.int64)
