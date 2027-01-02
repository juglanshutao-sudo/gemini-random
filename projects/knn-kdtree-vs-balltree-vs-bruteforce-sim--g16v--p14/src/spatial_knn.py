"""Exact k-NN Spatial Index Simulator (V2): KD-Tree, Ball-Tree (farthest-point pivot), Brute Force."""
from __future__ import annotations
import heapq
from typing import List, Optional, Tuple
import numpy as np


def brute_force_knn(X: np.ndarray, q: np.ndarray, k: int) -> Tuple[List[int], List[float], int]:
    if k <= 0 or len(X) == 0:
        return [], [], 0
    k_eff = min(k, len(X))
    d2 = np.sum((X - q) ** 2, axis=1)
    idx = np.argsort(d2)[:k_eff]
    return idx.tolist(), np.sqrt(d2[idx]).tolist(), len(X)


class KDNode:
    __slots__ = ("indices", "axis", "split", "left", "right")
    def __init__(self, indices, axis=-1, split=0.0, left=None, right=None):
        self.indices = indices
        self.axis = axis
        self.split = split
        self.left = left
        self.right = right


class KDTreeIndex:
    def __init__(self, X: np.ndarray, leaf_size: int = 16):
        self.X = np.asarray(X, dtype=np.float64)
        self.leaf_size = max(1, int(leaf_size))
        self.root = self._build(np.arange(len(self.X))) if len(self.X) > 0 else None

    def _build(self, idxs: np.ndarray) -> KDNode:
        if len(idxs) <= self.leaf_size:
            return KDNode(idxs)
        pts = self.X[idxs]
        axis = int(np.argmax(np.var(pts, axis=0)))
        order = idxs[np.argsort(pts[:, axis])]
        mid = len(order) // 2
        return KDNode(None, axis, float(self.X[order[mid], axis]), self._build(order[:mid]), self._build(order[mid:]))

    def query(self, q: np.ndarray, k: int) -> Tuple[List[int], List[float], int]:
        if k <= 0 or self.root is None:
            return [], [], 0
        k_eff = min(k, len(self.X))
        heap: List[Tuple[float, int]] = []
        evals = 0

        def search(node: Optional[KDNode]):
            nonlocal evals
            if node is None:
                return
            if node.indices is not None:
                d2 = np.sum((self.X[node.indices] - q) ** 2, axis=1)
                evals += len(node.indices)
                for idx, val in zip(node.indices, d2):
                    val_f = float(val)
                    if len(heap) < k_eff:
                        heapq.heappush(heap, (-val_f, int(idx)))
                    elif val_f < -heap[0][0]:
                        heapq.heapreplace(heap, (-val_f, int(idx)))
                return
            diff = float(q[node.axis] - node.split)
            near, far = (node.left, node.right) if diff <= 0.0 else (node.right, node.left)
            search(near)
            if len(heap) < k_eff or diff * diff < -heap[0][0]:
                search(far)

        search(self.root)
        res = sorted([(-d2, idx) for d2, idx in heap])
        return [idx for _, idx in res], [float(np.sqrt(d2)) for d2, _ in res], evals


class BallNode:
    __slots__ = ("indices", "center", "radius", "left", "right")
    def __init__(self, indices, center, radius, left=None, right=None):
        self.indices = indices
        self.center = center
        self.radius = radius
        self.left = left
        self.right = right


class BallTreeIndex:
    def __init__(self, X: np.ndarray, leaf_size: int = 16):
        self.X = np.asarray(X, dtype=np.float64)
        self.leaf_size = max(1, int(leaf_size))
        self.root = self._build(np.arange(len(self.X))) if len(self.X) > 0 else None

    def _build(self, idxs: np.ndarray) -> BallNode:
        pts = self.X[idxs]
        center = np.mean(pts, axis=0)
        radius = float(np.max(np.linalg.norm(pts - center, axis=1))) if len(pts) > 0 else 0.0
        if len(idxs) <= self.leaf_size:
            return BallNode(idxs, center, radius)
        # Farthest-point two-pivot ball projection split (Omohundro 1989)
        p1 = pts[int(np.argmax(np.sum((pts - center) ** 2, axis=1)))]
        p2 = pts[int(np.argmax(np.sum((pts - p1) ** 2, axis=1)))]
        vec = p2 - p1
        proj = (pts - p1) @ vec
        order = idxs[np.argsort(proj)]
        mid = len(order) // 2
        return BallNode(None, center, radius, self._build(order[:mid]), self._build(order[mid:]))

    def query(self, q: np.ndarray, k: int) -> Tuple[List[int], List[float], int]:
        if k <= 0 or self.root is None:
            return [], [], 0
        k_eff = min(k, len(self.X))
        heap: List[Tuple[float, int]] = []
        evals = 0

        def search(node: Optional[BallNode]):
            nonlocal evals
            if node is None:
                return
            dist_c = float(np.linalg.norm(q - node.center))
            min_possible = max(0.0, dist_c - node.radius)
            if len(heap) == k_eff and min_possible * min_possible >= -heap[0][0]:
                return
            if node.indices is not None:
                d2 = np.sum((self.X[node.indices] - q) ** 2, axis=1)
                evals += len(node.indices)
                for idx, val in zip(node.indices, d2):
                    val_f = float(val)
                    if len(heap) < k_eff:
                        heapq.heappush(heap, (-val_f, int(idx)))
                    elif val_f < -heap[0][0]:
                        heapq.heapreplace(heap, (-val_f, int(idx)))
                return
            dl = float(np.linalg.norm(q - node.left.center))
            dr = float(np.linalg.norm(q - node.right.center))
            first, second = (node.left, node.right) if dl <= dr else (node.right, node.left)
            search(first)
            search(second)

        search(self.root)
        res = sorted([(-d2, idx) for d2, idx in heap])
        return [idx for _, idx in res], [float(np.sqrt(d2)) for d2, _ in res], evals
