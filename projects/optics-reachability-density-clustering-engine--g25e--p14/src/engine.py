"""Pure-Python OPTICS (Ordering Points To Identify the Clustering Structure) engine."""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple


@dataclass
class OPTICSResult:
    ordering: List[int]
    reachability: List[float]
    core_distances: List[float]
    predecessors: List[int]


def _euclid(a: Sequence[float], b: Sequence[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


class OPTICS:
    """OPTICS density-based ordering and cluster extraction (Ankerst et al., 1999)."""

    def __init__(self, min_samples: int = 4, max_eps: float = float("inf")):
        if min_samples < 2:
            raise ValueError("min_samples must be >= 2")
        self.min_samples = min_samples
        self.max_eps = max_eps

    def fit(self, points: Sequence[Sequence[float]]) -> OPTICSResult:
        n = len(points)
        if n == 0:
            return OPTICSResult([], [], [], [])

        # Pairwise distance matrix
        dist = [[0.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                d = _euclid(points[i], points[j])
                dist[i][j] = d
                dist[j][i] = d

        # Core distances
        core = [float("inf")] * n
        neighbors_cache: List[List[int]] = []
        for i in range(n):
            nbrs = [j for j in range(n) if dist[i][j] <= self.max_eps]
            neighbors_cache.append(nbrs)
            if len(nbrs) >= self.min_samples:
                sorted_d = sorted(dist[i][j] for j in nbrs)
                core[i] = sorted_d[self.min_samples - 1]

        processed = [False] * n
        reach = [float("inf")] * n
        pred = [-1] * n
        ordering: List[int] = []

        def update_seeds(p: int, seeds: List[Tuple[float, int]]) -> None:
            c_dist = core[p]
            if math.isinf(c_dist):
                return
            for q in neighbors_cache[p]:
                if processed[q]:
                    continue
                new_reach = max(c_dist, dist[p][q])
                if new_reach < reach[q]:
                    reach[q] = new_reach
                    pred[q] = p
                    heapq.heappush(seeds, (new_reach, q))

        for i in range(n):
            if processed[i]:
                continue
            processed[i] = True
            ordering.append(i)
            seeds: List[Tuple[float, int]] = []
            update_seeds(i, seeds)
            while seeds:
                r_val, q = heapq.heappop(seeds)
                if processed[q]:
                    continue
                processed[q] = True
                ordering.append(q)
                update_seeds(q, seeds)

        return OPTICSResult(
            ordering=ordering,
            reachability=reach,
            core_distances=core,
            predecessors=pred,
        )

    @staticmethod
    def extract_dbscan(result: OPTICSResult, eps: float) -> List[int]:
        """Extract flat DBSCAN-equivalent clusters at threshold eps (-1 = noise)."""
        n = len(result.ordering)
        labels = [-1] * n
        cluster_id = -1
        for idx in result.ordering:
            if result.reachability[idx] > eps:
                if result.core_distances[idx] <= eps:
                    cluster_id += 1
                    labels[idx] = cluster_id
                else:
                    labels[idx] = -1
            else:
                labels[idx] = cluster_id
        return labels

    @staticmethod
    def extract_xi_valleys(
        result: OPTICSResult,
        xi: float = 0.05,
        min_cluster_size: int = 4,
    ) -> List[Tuple[int, int]]:
        """Extract variable-density cluster intervals (start_pos, end_pos) in reachability plot."""
        ordered_r = [result.reachability[i] for i in result.ordering]
        n = len(ordered_r)
        if n < min_cluster_size:
            return []

        def is_steep_down(pos: int) -> bool:
            if pos + 1 >= n:
                return False
            r_cur, r_nxt = ordered_r[pos], ordered_r[pos + 1]
            if math.isinf(r_cur) and not math.isinf(r_nxt):
                return True
            if math.isinf(r_cur) or math.isinf(r_nxt):
                return False
            return r_nxt <= r_cur * (1.0 - xi)

        def is_steep_up(pos: int) -> bool:
            if pos + 1 >= n:
                return False
            r_cur, r_nxt = ordered_r[pos], ordered_r[pos + 1]
            if not math.isinf(r_cur) and math.isinf(r_nxt):
                return True
            if math.isinf(r_cur) or math.isinf(r_nxt):
                return False
            return r_cur <= r_nxt * (1.0 - xi)

        clusters: List[Tuple[int, int]] = []
        sd_starts: List[int] = []
        for pos in range(n - 1):
            if is_steep_down(pos):
                sd_starts.append(pos)
            elif is_steep_up(pos) and sd_starts:
                start = sd_starts.pop()
                if (pos - start + 1) >= min_cluster_size:
                    clusters.append((start, pos))
        if sd_starts:
            start = sd_starts[0]
            if (n - 1 - start + 1) >= min_cluster_size:
                clusters.append((start, n - 1))
        return clusters
