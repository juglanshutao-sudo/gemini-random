#!/usr/bin/env python3
"""Pure-NumPy CART Decision Tree vs Random Forest with OOB Error & Permutation Importance (V2)."""
import argparse
from dataclasses import dataclass
from typing import Dict, Optional
import numpy as np


@dataclass
class Node:
    feature: Optional[int] = None
    threshold: Optional[float] = None
    left: Optional["Node"] = None
    right: Optional["Node"] = None
    value: Optional[int] = None


class CARTClassifier:
    def __init__(self, max_depth: int = 8, min_samples_split: int = 2, max_features: Optional[int] = None, rng=None):
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.max_features = max_features
        self.rng = rng or np.random.default_rng(42)
        self.root: Optional[Node] = None

    @staticmethod
    def _gini(y: np.ndarray) -> float:
        if len(y) == 0:
            return 0.0
        _, counts = np.unique(y, return_counts=True)
        p = counts / len(y)
        return float(1.0 - np.sum(p * p))

    def _best_split(self, X: np.ndarray, y: np.ndarray):
        n, d = X.shape
        feat_idx = np.arange(d)
        if self.max_features is not None and self.max_features < d:
            feat_idx = self.rng.choice(d, size=self.max_features, replace=False)
        best_gain, best_feat, best_thr = -1.0, None, None
        parent_imp = self._gini(y)
        for f in feat_idx:
            col = X[:, f]
            vals = np.unique(col)
            if len(vals) <= 1:
                continue
            thrs = 0.5 * (vals[:-1] + vals[1:])
            if len(thrs) > 32:
                idx = np.linspace(0, len(thrs) - 1, 32, dtype=int)
                thrs = thrs[idx]
            for thr in thrs:
                left_mask = col <= thr
                nl = int(np.sum(left_mask))
                nr = n - nl
                if nl == 0 or nr == 0:
                    continue
                gain = parent_imp - (nl / n) * self._gini(y[left_mask]) - (nr / n) * self._gini(y[~left_mask])
                if gain > best_gain:
                    best_gain, best_feat, best_thr = gain, int(f), float(thr)
        return best_feat, best_thr, best_gain

    def _build(self, X: np.ndarray, y: np.ndarray, depth: int) -> Node:
        vals, counts = np.unique(y, return_counts=True)
        maj = int(vals[np.argmax(counts)])
        if depth >= self.max_depth or len(y) < self.min_samples_split or len(vals) == 1:
            return Node(value=maj)
        feat, thr, gain = self._best_split(X, y)
        if feat is None or gain <= 1e-12:
            return Node(value=maj)
        mask = X[:, feat] <= thr
        return Node(
            feature=feat,
            threshold=thr,
            left=self._build(X[mask], y[mask], depth + 1),
            right=self._build(X[~mask], y[~mask], depth + 1),
        )

    def fit(self, X: np.ndarray, y: np.ndarray):
        self.root = self._build(X, y, 0)
        return self

    def _pred_one(self, x: np.ndarray) -> int:
        node = self.root
        while node.value is None:
            node = node.left if x[node.feature] <= node.threshold else node.right
        return node.value

    def predict(self, X: np.ndarray) -> np.ndarray:
        return np.array([self._pred_one(x) for x in X], dtype=int)


class RandomForestOOB:
    def __init__(self, n_estimators: int = 25, max_depth: int = 8, seed: int = 42):
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.seed = seed
        self.trees = []
        self.oob_score_: float = float("nan")

    def fit(self, X: np.ndarray, y: np.ndarray):
        n, d = X.shape
        max_feat = max(1, int(np.sqrt(d)))
        rng = np.random.default_rng(self.seed)
        classes = np.unique(y)
        oob_votes = np.zeros((n, len(classes)), dtype=int)
        oob_counts = np.zeros(n, dtype=int)
        self.trees = []
        for _ in range(self.n_estimators):
            idx = rng.integers(0, n, size=n)
            in_bag = np.zeros(n, dtype=bool)
            in_bag[idx] = True
            tree = CARTClassifier(max_depth=self.max_depth, max_features=max_feat, rng=rng)
            tree.fit(X[idx], y[idx])
            self.trees.append(tree)
            oob_idx = np.where(~in_bag)[0]
            if len(oob_idx) > 0:
                preds = tree.predict(X[oob_idx])
                for i_sample, p in zip(oob_idx, preds):
                    c_idx = int(np.searchsorted(classes, p))
                    oob_votes[i_sample, c_idx] += 1
                    oob_counts[i_sample] += 1
        valid = oob_counts > 0
        if np.any(valid):
            oob_pred = classes[np.argmax(oob_votes[valid], axis=1)]
            self.oob_score_ = float(np.mean(oob_pred == y[valid]))
        else:
            self.oob_score_ = float("nan")
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        all_preds = np.array([t.predict(X) for t in self.trees])
        out = []
        for j in range(X.shape[0]):
            vals, counts = np.unique(all_preds[:, j], return_counts=True)
            out.append(int(vals[np.argmax(counts)]))
        return np.array(out, dtype=int)


def permutation_importance(model, X: np.ndarray, y: np.ndarray, n_repeats: int = 5, seed: int = 42) -> Dict[str, np.ndarray]:
    """Compute model-agnostic permutation feature importance (accuracy drop)."""
    rng = np.random.default_rng(seed)
    base_acc = float(np.mean(model.predict(X) == y))
    d = X.shape[1]
    drops = np.zeros((d, n_repeats), dtype=np.float64)
    for f in range(d):
        Xp = X.copy()
        for r in range(n_repeats):
            Xp[:, f] = rng.permutation(X[:, f])
            drops[f, r] = base_acc - float(np.mean(model.predict(Xp) == y))
    return {"importances_mean": np.mean(drops, axis=1), "importances_std": np.std(drops, axis=1), "baseline_acc": base_acc}


def main():
    parser = argparse.ArgumentParser(description="Compare CART Decision Tree vs Random Forest OOB & Permutation Importance.")
    parser.add_argument("--n-estimators", type=int, default=25)
    parser.add_argument("--max-depth", type=int, default=8)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    X = rng.normal(size=(360, 6))
    y = ((X[:, 0] + X[:, 1] + 0.6 * X[:, 0] * X[:, 1]) > 0).astype(int)
    X_tr, y_tr, X_te, y_te = X[:260], y[:260], X[260:], y[260:]
    tree = CARTClassifier(max_depth=args.max_depth).fit(X_tr, y_tr)
    rf = RandomForestOOB(n_estimators=args.n_estimators, max_depth=args.max_depth, seed=args.seed).fit(X_tr, y_tr)
    imp = permutation_importance(rf, X_te, y_te, n_repeats=5, seed=args.seed)
    print(f"CART Test Acc: {np.mean(tree.predict(X_te) == y_te):.3f}")
    print(f"RF   Test Acc: {np.mean(rf.predict(X_te) == y_te):.3f} | OOB Acc: {rf.oob_score_:.3f}")
    print("Permutation Importance:", [round(float(v), 4) for v in imp["importances_mean"]])


if __name__ == "__main__":
    main()
