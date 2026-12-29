"""Pure-NumPy ANN Retrieval Indexes: Exact, IVF-Flat, LSH (SimHash), and HNSW."""
from __future__ import annotations
import heapq
import math
from typing import Dict, List, Tuple
import numpy as np


def l2_sq_batch(vecs: np.ndarray, q: np.ndarray) -> np.ndarray:
    diff = vecs - q
    return np.einsum("ij,ij->i", diff, diff)


def l2_sq_single(a: np.ndarray, b: np.ndarray) -> float:
    d = a - b
    return float(np.dot(d, d))


def make_clustered_dataset(n_base: int = 4000, n_queries: int = 120, dim: int = 64, n_clusters: int = 40, seed: int = 42):
    rng = np.random.default_rng(seed)
    centers = rng.normal(0.0, 1.0, size=(n_clusters, dim))
    centers /= np.linalg.norm(centers, axis=1, keepdims=True) + 1e-12
    labels = rng.integers(0, n_clusters, size=n_base)
    base = centers[labels] + rng.normal(0.0, 0.28, size=(n_base, dim))
    base /= np.linalg.norm(base, axis=1, keepdims=True) + 1e-12

    q_labels = rng.integers(0, n_clusters, size=n_queries)
    queries = centers[q_labels] + rng.normal(0.0, 0.30, size=(n_queries, dim))
    queries /= np.linalg.norm(queries, axis=1, keepdims=True) + 1e-12
    return base.astype(np.float32), queries.astype(np.float32)


class ExactBruteForce:
    def __init__(self, base: np.ndarray):
        self.base = base

    def search(self, q: np.ndarray, k: int = 10) -> Tuple[np.ndarray, int]:
        dists = l2_sq_batch(self.base, q)
        idx = np.argpartition(dists, k)[:k]
        idx = idx[np.argsort(dists[idx])]
        return idx, len(self.base)


class IVFFlat:
    """Inverted File Index with K-Means quantization."""
    def __init__(self, base: np.ndarray, nlist: int = 64, n_iter: int = 12, seed: int = 42):
        self.base = base
        self.nlist = nlist
        rng = np.random.default_rng(seed)
        init_idx = rng.choice(len(base), size=nlist, replace=False)
        centroids = base[init_idx].copy()
        for _ in range(n_iter):
            # Assign via matrix multiplication (unit-ish vectors, exact L2)
            # ||x - c||^2 = ||x||^2 + ||c||^2 - 2 x.c
            b_norm = np.einsum("ij,ij->i", base, base)[:, None]
            c_norm = np.einsum("ij,ij->i", centroids, centroids)[None, :]
            dmat = b_norm + c_norm - 2.0 * (base @ centroids.T)
            assign = np.argmin(dmat, axis=1)
            for c in range(nlist):
                mask = assign == c
                if np.any(mask):
                    centroids[c] = base[mask].mean(axis=0)
        self.centroids = centroids
        self.lists: List[np.ndarray] = [np.where(assign == c)[0] for c in range(nlist)]

    def search(self, q: np.ndarray, k: int = 10, nprobe: int = 8) -> Tuple[np.ndarray, int]:
        c_dists = l2_sq_batch(self.centroids, q)
        probes = np.argpartition(c_dists, min(nprobe, self.nlist - 1))[:nprobe]
        cand_ids = np.concatenate([self.lists[p] for p in probes if len(self.lists[p]) > 0])
        dist_evals = self.nlist + len(cand_ids)
        if len(cand_ids) == 0:
            return np.array([], dtype=np.int64), dist_evals
        dists = l2_sq_batch(self.base[cand_ids], q)
        kk = min(k, len(cand_ids))
        top = np.argpartition(dists, kk - 1)[:kk]
        top = top[np.argsort(dists[top])]
        return cand_ids[top], dist_evals


class LSHRandomHyperplane:
    """Multi-table SimHash LSH with exact re-ranking of union candidates."""
    def __init__(self, base: np.ndarray, num_tables: int = 12, bits: int = 9, seed: int = 42):
        self.base = base
        self.num_tables = num_tables
        self.bits = bits
        rng = np.random.default_rng(seed)
        self.planes = rng.normal(0.0, 1.0, size=(num_tables, bits, base.shape[1])).astype(np.float32)
        self.powers = (1 << np.arange(bits, dtype=np.int64))
        self.tables: List[Dict[int, List[int]]] = [{} for _ in range(num_tables)]
        for t in range(num_tables):
            proj = (base @ self.planes[t].T) >= 0.0
            hashes = proj.astype(np.int64) @ self.powers
            tbl = self.tables[t]
            for idx, h in enumerate(hashes):
                hi = int(h)
                if hi not in tbl:
                    tbl[hi] = [idx]
                else:
                    tbl[hi].append(idx)

    def search(self, q: np.ndarray, k: int = 10) -> Tuple[np.ndarray, int]:
        cands = set()
        for t in range(self.num_tables):
            h = int(((self.planes[t] @ q) >= 0.0).astype(np.int64) @ self.powers)
            bucket = self.tables[t].get(h)
            if bucket:
                cands.update(bucket)
        if not cands:
            return np.array([], dtype=np.int64), 0
        cand_arr = np.fromiter(cands, dtype=np.int64)
        dists = l2_sq_batch(self.base[cand_arr], q)
        kk = min(k, len(cand_arr))
        top = np.argpartition(dists, kk - 1)[:kk]
        top = top[np.argsort(dists[top])]
        return cand_arr[top], len(cand_arr)


class HNSWGraph:
    """Pure-Python/NumPy Hierarchical Navigable Small World (Malkov & Yashunin 2018)."""
    def __init__(self, base: np.ndarray, M: int = 12, ef_construction: int = 40, seed: int = 42):
        self.base = base
        self.M = M
        self.M_max0 = 2 * M
        self.ef_construction = ef_construction
        self.mL = 1.0 / math.log(max(2, M))
        self.rng = np.random.default_rng(seed)
        self.levels: List[Dict[int, List[int]]] = []
        self.entry_point: int = -1
        self.max_level: int = -1
        self._build()

    def _random_level(self) -> int:
        u = max(1e-12, float(self.rng.random()))
        return int(-math.log(u) * self.mL)

    def _search_layer(self, q: np.ndarray, ep: int, ef: int, level: int) -> Tuple[List[Tuple[float, int]], int]:
        visited = {ep}
        d_ep = l2_sq_single(self.base[ep], q)
        evals = 1
        # min-heap of candidates to expand: (dist, node)
        cands = [(d_ep, ep)]
        # max-heap of best ef results: (-dist, node)
        best = [(-d_ep, ep)]
        graph = self.levels[level]

        while cands:
            d_curr, curr = heapq.heappop(cands)
            worst_best = -best[0][0]
            if d_curr > worst_best and len(best) >= ef:
                break
            for nb in graph.get(curr, ()):
                if nb in visited:
                    continue
                visited.add(nb)
                d_nb = l2_sq_single(self.base[nb], q)
                evals += 1
                if len(best) < ef or d_nb < -best[0][0]:
                    heapq.heappush(cands, (d_nb, nb))
                    heapq.heappush(best, (-d_nb, nb))
                    if len(best) > ef:
                        heapq.heappop(best)

        res = [(-nd, node) for nd, node in best]
        res.sort(key=lambda x: x[0])
        return res, evals

    def _build(self) -> None:
        for idx in range(len(self.base)):
            vec = self.base[idx]
            lvl = self._random_level()
            while len(self.levels) <= lvl:
                self.levels.append({})
            for l in range(lvl + 1):
                self.levels[l][idx] = []

            if self.entry_point == -1:
                self.entry_point = idx
                self.max_level = lvl
                continue

            curr = self.entry_point
            d_curr = l2_sq_single(self.base[curr], vec)
            for l in range(self.max_level, lvl, -1):
                improved = True
                while improved:
                    improved = False
                    for nb in self.levels[l].get(curr, ()):
                        d_nb = l2_sq_single(self.base[nb], vec)
                        if d_nb < d_curr:
                            d_curr = d_nb
                            curr = nb
                            improved = True

            for l in range(min(lvl, self.max_level), -1, -1):
                found, _ = self._search_layer(vec, curr, self.ef_construction, l)
                m_lim = self.M_max0 if l == 0 else self.M
                neighbors = [node for _, node in found[:m_lim] if node != idx]
                self.levels[l][idx] = neighbors
                for nb in neighbors:
                    nb_list = self.levels[l][nb]
                    nb_list.append(idx)
                    if len(nb_list) > m_lim:
                        # prune farthest
                        nb_vec = self.base[nb]
                        nb_list.sort(key=lambda u: l2_sq_single(self.base[u], nb_vec))
                        del nb_list[m_lim:]
                if found:
                    curr = found[0][1]

            if lvl > self.max_level:
                self.entry_point = idx
                self.max_level = lvl

    def search(self, q: np.ndarray, k: int = 10, ef_search: int = 48) -> Tuple[np.ndarray, int]:
        if self.entry_point == -1:
            return np.array([], dtype=np.int64), 0
        curr = self.entry_point
        d_curr = l2_sq_single(self.base[curr], q)
        evals = 1
        for l in range(self.max_level, 0, -1):
            improved = True
            while improved:
                improved = False
                for nb in self.levels[l].get(curr, ()):
                    d_nb = l2_sq_single(self.base[nb], q)
                    evals += 1
                    if d_nb < d_curr:
                        d_curr = d_nb
                        curr = nb
                        improved = True
        found, e0 = self._search_layer(q, curr, max(ef_search, k), 0)
        evals += e0
        top = np.array([node for _, node in found[:k]], dtype=np.int64)
        return top, evals
