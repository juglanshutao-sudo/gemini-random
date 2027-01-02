"""Pure-Python OPTICS (Ordering Points To Identify the Clustering Structure, Ankerst et al. 1999)."""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from typing import List, Sequence, Tuple


@dataclass
class OPTICSResult:
    ordering: List[int]
    reachability: List[float]
    core_distances: List[float]
    predecessors: List[int]


def _euclid(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b):
        raise ValueError(f"Point dimension mismatch: {len(a)} vs {len(b)}")
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


class OPTICS:
    """OPTICS density-based ordering and cluster extraction."""

    def __init__(self, min_samples: int = 4, max_eps: float = float("inf")):
        if min_samples < 2:
            raise ValueError("min_samples must be >= 2")
        self.min_samples = min_samples
        self.max_eps = max_eps

    def fit(self, points: Sequence[Sequence[float]]) -> OPTICSResult:
        n = len(points)
        if n == 0:
            return OPTICSResult([], [], [], [])
        dim = len(points[0])
        for p in points:
            if len(p) != dim:
                raise ValueError("All points must have the same dimensionality.")

        dist = [[0.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                d = _euclid(points[i], points[j])
                dist[i][j] = d
                dist[j][i] = d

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
                _, q = heapq.heappop(seeds)
                if processed[q]:
                    continue
                processed[q] = True
                ordering.append(q)
                update_seeds(q, seeds)

        return OPTICSResult(ordering=ordering, reachability=reach, core_distances=core, predecessors=pred)

    @staticmethod
    def extract_dbscan(result: OPTICSResult, eps: float) -> List[int]:
        n = len(result.ordering)
        if sorted(result.ordering) != list(range(n)):
            raise ValueError("Invalid OPTICS ordering permutation.")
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
        """V2 Fix (R5 P0): Ankerst et al. (1999) Xi extraction with mib tracking (never spans inf spikes)."""
        r_plot = [result.reachability[i] for i in result.ordering]
        n = len(r_plot)
        if n < min_cluster_size:
            return []
        finite_vals = [v for v in r_plot if not math.isinf(v)]
        if not finite_vals:
            return []
        cap = max(finite_vals) * 10.0 + 1.0
        # Append sentinel cap at end to close trailing valley
        r = [cap if math.isinf(v) else v for v in r_plot] + [cap]

        def steep_down(i: int) -> bool:
            return r[i + 1] <= r[i] * (1.0 - xi)

        def steep_up(i: int) -> bool:
            return r[i] <= r[i + 1] * (1.0 - xi)

        clusters: List[Tuple[int, int]] = []
        # Each SDA entry: [start_idx, start_reach, mib]
        sdas: List[List[float]] = []
        mib = 0.0
        i = 0
        while i < n:
            mib = max(mib, r[i])
            if steep_down(i):
                # Filter SDAs violated by mib
                sdas = [s for s in sdas if s[1] * (1.0 - xi) >= mib]
                for s in sdas:
                    s[2] = max(s[2], mib)
                start = i
                while i + 1 < n and steep_down(i + 1):
                    i += 1
                sdas.append([float(start), r[start], 0.0])
                mib = r[i + 1]
                i += 1
            elif steep_up(i):
                sdas = [s for s in sdas if s[1] * (1.0 - xi) >= mib]
                for s in sdas:
                    s[2] = max(s[2], mib)
                end = i
                while i + 1 < n and steep_up(i + 1):
                    i += 1
                    end = i
                end_reach = r[end + 1]
                for s in reversed(sdas):
                    s_idx, s_reach, s_mib = int(s[0]), s[1], s[2]
                    if end_reach * (1.0 - xi) >= s_mib and (end - s_idx + 1) >= min_cluster_size:
                        # Exclude infinite-reachability spikes inside the valley
                        if all(not math.isinf(r_plot[k]) for k in range(s_idx + 1, end + 1)):
                            clusters.append((s_idx, end))
                            break
                mib = r[end + 1]
                i = end + 1
            else:
                i += 1
        return clusters
