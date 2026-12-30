"""Exact k-NN Spatial Index Simulator: KD-Tree vs Ball-Tree vs Brute-Force with Node-Visit Counters."""
from __future__ import annotations
from dataclasses import dataclass
import heapq
from typing import List, Optional, Tuple
import numpy as np


@dataclass
class KDNode:
    indices: np.ndarray
    axis: int = -1
    split: float = 0.0
    left: Optional["KDNode"] = None
    right: Optional["KDNode"] = None


class KDTreeIndex:
    def __init__(self, X: np.ndarray, leaf_size: int = 16):
        self.X = np.asarray(X, dtype=float)
        self.leaf_size = leaf_size
        self.root = self._build(np.arange(len(self.X)))

    def _build(self, idx: np.ndarray) -> KDNode:
        if len(idx) <= self.leaf_size:
            return KDNode(indices=idx)
        pts = self.X[idx]
        axis = int(np.argmax(np.var(pts, axis=0)))
        order = np.argsort(pts[:, axis])
        mid = len(idx) // 2
        split = float(pts[order[mid], axis])
        return KDNode(
            indices=np.empty(0, dtype=int),
            axis=axis,
            split=split,
            left=self._build(idx[order[:mid]]),
            right=self._build(idx[order[mid:]]),
        )

    def query(self, q: np.ndarray, k: int = 5) -> Tuple[List[int], List[float], int]:
        heap: List[Tuple[float, int]] = []  # max-heap via (-dist, idx)
        dist_evals = 0

        def _search(node: KDNode):
            nonlocal dist_evals
            if node.axis == -1:
                pts = self.X[node.indices]
                d2 = np.sum((pts - q) ** 2, axis=1)
                dist_evals += len(node.indices)
                for ii, val in zip(node.indices, d2):
                    val_f = float(val)
                    if len(heap) < k:
                        heapq.heappush(heap, (-val_f, int(ii)))
                    elif val_f < -heap[0][0]:
                        heapq.heapreplace(heap, (-val_f, int(ii)))
                return
            diff = float(q[node.axis] - node.split)
            near, far = (node.left, node.right) if diff <= 0.0 else (node.right, node.left)
            _search(near)
            if len(heap) < k or diff * diff < -heap[0][0]:
                _search(far)

        _search(self.root)
        res = sorted([(-d2, idx) for d2, idx in heap])
        return [idx for _, idx in res], [float(np.sqrt(d2)) for d2, _ in res], dist_evals


@dataclass
class BallNode:
    center: np.ndarray
    radius: float
    indices: np.ndarray
    left: Optional["BallNode"] = None
    right: Optional["BallNode"] = None


class BallTreeIndex:
    def __init__(self, X: np.ndarray, leaf_size: int = 16):
        self.X = np.asarray(X, dtype=float)
        self.leaf_size = leaf_size
        self.root = self._build(np.arange(len(self.X)))

    def _build(self, idx: np.ndarray) -> BallNode:
        pts = self.X[idx]
        center = np.mean(pts, axis=0)
        radius = float(np.max(np.linalg.norm(pts - center, axis=1))) if len(idx) > 0 else 0.0
        if len(idx) <= self.leaf_size:
            return BallNode(center=center, radius=radius, indices=idx)
        axis = int(np.argmax(np.var(pts, axis=0)))
        order = np.argsort(pts[:, axis])
        mid = len(idx) // 2
        return BallNode(
            center=center,
            radius=radius,
            indices=np.empty(0, dtype=int),
            left=self._build(idx[order[:mid]]),
            right=self._build(idx[order[mid:]]),
        )

    def query(self, q: np.ndarray, k: int = 5) -> Tuple[List[int], List[float], int]:
        heap: List[Tuple[float, int]] = []
        dist_evals = 0

        def _search(node: BallNode):
            nonlocal dist_evals
            lb = max(0.0, float(np.linalg.norm(q - node.center)) - node.radius)
            if len(heap) == k and lb >= -heap[0][0]:
                return
            if node.left is None:
                pts = self.X[node.indices]
                ds = np.linalg.norm(pts - q, axis=1)
                dist_evals += len(node.indices)
                for ii, val in zip(node.indices, ds):
                    val_f = float(val)
                    if len(heap) < k:
                        heapq.heappush(heap, (-val_f, int(ii)))
                    elif val_f < -heap[0][0]:
                        heapq.heapreplace(heap, (-val_f, int(ii)))
                return
            dl = float(np.linalg.norm(q - node.left.center))
            dr = float(np.linalg.norm(q - node.right.center))
            first, second = (node.left, node.right) if dl <= dr else (node.right, node.left)
            _search(first)
            _search(second)

        _search(self.root)
        res = sorted([(-d, idx) for d, idx in heap])
        return [idx for _, idx in res], [d for d, _ in res], dist_evals


def brute_force_knn(X: np.ndarray, q: np.ndarray, k: int = 5) -> Tuple[List[int], List[float], int]:
    ds = np.linalg.norm(X - q, axis=1)
    idx = np.argsort(ds)[:k]
    return [int(i) for i in idx], [float(ds[i]) for i in idx], len(X)
