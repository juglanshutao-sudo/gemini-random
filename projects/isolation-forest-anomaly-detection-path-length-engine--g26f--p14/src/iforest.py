"""Pure-Python Isolation Forest (Liu, Ting & Zhou, ICDM 2008) anomaly detection engine."""
from __future__ import annotations
import math
import random
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

EULER_MASCHERONI = 0.5772156649015329


def c_factor(n: int) -> float:
    """Average path length of unsuccessful search in a BST of n items (Eq. 1 in Liu et al. 2008)."""
    if n <= 1:
        return 0.0
    if n == 2:
        return 1.0
    h = math.log(n - 1) + EULER_MASCHERONI
    return 2.0 * h - (2.0 * (n - 1) / n)


@dataclass
class ITreeNode:
    size: int
    split_attr: Optional[int] = None
    split_val: Optional[float] = None
    left: Optional["ITreeNode"] = None
    right: Optional["ITreeNode"] = None

    @property
    def is_leaf(self) -> bool:
        return self.left is None and self.right is None


def build_itree(data: Sequence[Sequence[float]], depth: int, max_depth: int, rng: random.Random) -> ITreeNode:
    n = len(data)
    if depth >= max_depth or n <= 1:
        return ITreeNode(size=n)
    dim = len(data[0])
    # Choose an attribute with non-zero range
    attrs = list(range(dim))
    rng.shuffle(attrs)
    for attr in attrs:
        col = [row[attr] for row in data]
        lo, hi = min(col), max(col)
        if hi > lo:
            split_val = rng.uniform(lo, hi)
            left_data = [row for row in data if row[attr] < split_val]
            right_data = [row for row in data if row[attr] >= split_val]
            return ITreeNode(
                size=n,
                split_attr=attr,
                split_val=split_val,
                left=build_itree(left_data, depth + 1, max_depth, rng),
                right=build_itree(right_data, depth + 1, max_depth, rng),
            )
    return ITreeNode(size=n)


def path_length(x: Sequence[float], node: ITreeNode, depth: int = 0) -> float:
    if node.is_leaf:
        return float(depth) + c_factor(node.size)
    assert node.split_attr is not None and node.split_val is not None
    if x[node.split_attr] < node.split_val:
        assert node.left is not None
        return path_length(x, node.left, depth + 1)
    assert node.right is not None
    return path_length(x, node.right, depth + 1)


class IsolationForest:
    def __init__(self, n_trees: int = 100, sample_size: int = 256, seed: int = 2614) -> None:
        self.n_trees = n_trees
        self.sample_size = sample_size
        self.seed = seed
        self.trees: List[ITreeNode] = []
        if sample_size < 2:
            raise ValueError('sample_size must be >= 2')
        self._psi = 0
        self._dim = 0

    def fit(self, data: Sequence[Sequence[float]]) -> "IsolationForest":
        n = len(data)
        if n == 0 or len(data[0]) == 0:
            raise ValueError('Empty dataset or zero features')
        self._dim = len(data[0])
        if any(len(row) != self._dim for row in data):
            raise ValueError('Ragged feature rows')
        if any(math.isnan(v) or math.isinf(v) for row in data for v in row):
            raise ValueError('Non-finite value in dataset')
        self._psi = min(self.sample_size, n)
        max_depth = math.ceil(math.log2(max(self._psi, 2)))
        rng = random.Random(self.seed)
        self.trees = []
        for _ in range(self.n_trees):
            sample = rng.sample(data, self._psi) if self._psi < n else list(data)
            self.trees.append(build_itree(sample, 0, max_depth, rng))
        return self

    def anomaly_score(self, x: Sequence[float]) -> float:
        """Return s(x, psi) = 2^(-E[h(x)] / c(psi)) in (0, 1]. Higher => more anomalous."""
        if not self.trees:
            raise RuntimeError('Model not fitted')
        if len(x) != self._dim:
            raise ValueError(f'Expected {self._dim} features, got {len(x)}')
        if any(math.isnan(v) or math.isinf(v) for v in x):
            raise ValueError('Non-finite value in query sample')
        avg_h = sum(path_length(x, t) for t in self.trees) / len(self.trees)
        c_psi = c_factor(self._psi)
        if c_psi <= 0.0:
            return 0.5
        return 2.0 ** (-avg_h / c_psi)

    def score_samples(self, data: Sequence[Sequence[float]]) -> List[float]:
        return [self.anomaly_score(x) for x in data]


def compute_roc_auc(y_true: Sequence[int], scores: Sequence[float]) -> float:
    """Exact ROC-AUC via pairwise concordance."""
    if len(y_true) != len(scores):
        raise ValueError('y_true and scores length mismatch')
    pos = [s for y, s in zip(y_true, scores) if y == 1]
    neg = [s for y, s in zip(y_true, scores) if y == 0]
    if not pos or not neg:
        raise ValueError("Need both positive and negative labels")
    wins = 0.0
    for p in pos:
        for n in neg:
            if p > n:
                wins += 1.0
            elif p == n:
                wins += 0.5
    return wins / (len(pos) * len(neg))
