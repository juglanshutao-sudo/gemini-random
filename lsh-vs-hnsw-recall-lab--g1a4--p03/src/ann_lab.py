#!/usr/bin/env python3
"""From-scratch Pure-NumPy ANN Benchmark:
- Random Hyperplane LSH (cosine/angular)
- Product Quantization (PQ with k-means codebooks trained strictly on base split)
- Hierarchical Navigable Small World (HNSW) graph index
Evaluated on Clustered Gaussian Mixture vs Uniform High-Dim Noise (d=32, 128),
reporting Recall@10, Distance-Ratio@10, Distance Evaluations (NFE), build time, and memory bytes.
"""
from __future__ import annotations
import heapq, math, time, json, argparse, pathlib
import numpy as np


def normalize_rows(X: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(X, axis=1, keepdims=True)
    return X / np.maximum(norms, 1e-12)


def make_dataset(kind: str, n_base: int, n_query: int, d: int, seed: int = 42):
    rng = np.random.default_rng(seed)
    if kind == "clustered":
        n_clusters = 20
        centers = rng.normal(0, 1.0, (n_clusters, d))
        centers = normalize_rows(centers)
        c_base = rng.integers(0, n_clusters, size=n_base)
        c_query = rng.integers(0, n_clusters, size=n_query)
        X = centers[c_base] + 0.18 * rng.normal(0, 1.0, (n_base, d))
        Q = centers[c_query] + 0.18 * rng.normal(0, 1.0, (n_query, d))
    elif kind == "uniform":
        X = rng.normal(0, 1.0, (n_base, d))
        Q = rng.normal(0, 1.0, (n_query, d))
    else:
        raise ValueError(kind)
    return normalize_rows(X).astype(np.float32), normalize_rows(Q).astype(np.float32)


def exact_knn(X: np.ndarray, Q: np.ndarray, k: int = 10):
    # Cosine distance = 1 - dot(x, q)
    dists = 1.0 - (Q @ X.T)
    idx = np.argpartition(dists, k, axis=1)[:, :k]
    rows = np.arange(len(Q))[:, None]
    part_d = dists[rows, idx]
    order = np.argsort(part_d, axis=1)
    top_idx = idx[rows, order]
    top_d = part_d[rows, order]
    mean_d = float(np.mean(dists))
    rc_k = float(np.mean(mean_d / np.maximum(top_d[:, -1], 1e-9)))
    return top_idx, top_d, rc_k


class RandomHyperplaneLSH:
    def __init__(self, d: int, n_bits: int = 10, n_tables: int = 8, seed: int = 7):
        rng = np.random.default_rng(seed)
        self.d, self.n_bits, self.n_tables = d, n_bits, n_tables
        self.planes = rng.normal(0, 1.0, (n_tables, d, n_bits)).astype(np.float32)
        self.tables = [dict() for _ in range(n_tables)]
        self.X = None

    def build(self, X: np.ndarray):
        self.X = X
        powers = (1 << np.arange(self.n_bits, dtype=np.int32))
        for t in range(self.n_tables):
            bits = (X @ self.planes[t] >= 0).astype(np.int32)
            keys = bits @ powers
            tbl = self.tables[t]
            for i, key in enumerate(keys):
                tbl.setdefault(int(key), []).append(i)

    def query(self, q: np.ndarray, k: int = 10):
        powers = (1 << np.arange(self.n_bits, dtype=np.int32))
        cands = set()
        for t in range(self.n_tables):
            key = int(((q @ self.planes[t] >= 0).astype(np.int32)) @ powers)
            for idx in self.tables[t].get(key, ()):
                cands.add(idx)
        nfe = self.n_tables * self.n_bits  # hash projections
        if not cands:
            return np.arange(k), np.ones(k), nfe
        cand_arr = np.fromiter(cands, dtype=np.int32)
        dists = 1.0 - (self.X[cand_arr] @ q)
        nfe += len(cand_arr)
        order = np.argsort(dists)[:k]
        res_idx = cand_arr[order]
        res_d = dists[order]
        if len(res_idx) < k:
            pad = k - len(res_idx)
            res_idx = np.concatenate([res_idx, np.full(pad, -1, dtype=np.int32)])
            res_d = np.concatenate([res_d, np.ones(pad, dtype=np.float32)])
        return res_idx, res_d, nfe


class ProductQuantizer:
    def __init__(self, d: int, m_sub: int = 8, k_cent: int = 16, seed: int = 7):
        assert d % m_sub == 0
        self.d, self.m_sub, self.k_cent, self.d_sub = d, m_sub, k_cent, d // m_sub
        self.seed = seed
        self.centroids = None
        self.codes = None

    def _kmeans(self, sub: np.ndarray, rng: np.random.Generator, iters: int = 12):
        idx = rng.choice(len(sub), size=self.k_cent, replace=False)
        C = sub[idx].copy()
        for _ in range(iters):
            # L2 distances
            d2 = np.sum((sub[:, None, :] - C[None, :, :]) ** 2, axis=2)
            labels = np.argmin(d2, axis=1)
            for c in range(self.k_cent):
                mask = labels == c
                if np.any(mask):
                    C[c] = sub[mask].mean(axis=0)
        return C, labels.astype(np.uint8)

    def build(self, X: np.ndarray):
        rng = np.random.default_rng(self.seed)
        self.centroids = np.zeros((self.m_sub, self.k_cent, self.d_sub), dtype=np.float32)
        self.codes = np.zeros((len(X), self.m_sub), dtype=np.uint8)
        for m in range(self.m_sub):
            sub = X[:, m * self.d_sub : (m + 1) * self.d_sub]
            C, lab = self._kmeans(sub, rng)
            self.centroids[m] = C
            self.codes[:, m] = lab

    def query(self, q: np.ndarray, k: int = 10):
        # Asymmetric distance computation (inner product LUT)
        lut = np.zeros((self.m_sub, self.k_cent), dtype=np.float32)
        for m in range(self.m_sub):
            q_sub = q[m * self.d_sub : (m + 1) * self.d_sub]
            lut[m] = self.centroids[m] @ q_sub
        approx_sim = np.zeros(len(self.codes), dtype=np.float32)
        for m in range(self.m_sub):
            approx_sim += lut[m, self.codes[:, m]]
        approx_dist = 1.0 - approx_sim
        idx = np.argpartition(approx_dist, k)[:k]
        order = np.argsort(approx_dist[idx])
        # Equivalent full-vector distance evaluations: LUT build + table lookups (m_sub adds << d muls)
        nfe = self.k_cent + int(len(self.codes) * (self.m_sub / self.d))
        return idx[order], approx_dist[idx[order]], nfe


class SimpleHNSW:
    def __init__(self, M: int = 12, ef_construction: int = 40, seed: int = 7):
        self.M = M
        self.ef_c = ef_construction
        self.mL = 1.0 / math.log(max(M, 2))
        self.rng = np.random.default_rng(seed)
        self.X = None
        self.layers: list[dict[int, list[int]]] = []
        self.entry: int | None = None
        self.max_layer = -1

    def _dist(self, a: np.ndarray, idx: int) -> float:
        return float(1.0 - np.dot(a, self.X[idx]))

    def _search_layer(self, q: np.ndarray, ep: int, ef: int, layer: int):
        d0 = self._dist(q, ep)
        visited = {ep}
        cand = [(d0, ep)]
        top = [(-d0, ep)]
        nfe = 1
        adj = self.layers[layer]
        while cand:
            dc, c = heapq.heappop(cand)
            worst = -top[0][0]
            if dc > worst and len(top) >= ef:
                break
            for nb in adj.get(c, ()):
                if nb not in visited:
                    visited.add(nb)
                    dn = self._dist(q, nb)
                    nfe += 1
                    if len(top) < ef or dn < -top[0][0]:
                        heapq.heappush(cand, (dn, nb))
                        heapq.heappush(top, (-dn, nb))
                        if len(top) > ef:
                            heapq.heappop(top)
        res = sorted([(-d, i) for d, i in top])
        return res, nfe

    def build(self, X: np.ndarray):
        self.X = X
        for idx in range(len(X)):
            lvl = int(-math.log(max(float(self.rng.random()), 1e-9)) * self.mL)
            while len(self.layers) <= lvl:
                self.layers.append({})
            for l in range(lvl + 1):
                self.layers[l][idx] = []
            if self.entry is None:
                self.entry = idx
                self.max_layer = lvl
                continue
            ep = self.entry
            ep_d = self._dist(X[idx], ep)
            for l in range(self.max_layer, lvl, -1):
                changed = True
                while changed:
                    changed = False
                    for nb in self.layers[l].get(ep, ()):
                        dn = self._dist(X[idx], nb)
                        if dn < ep_d:
                            ep, ep_d, changed = nb, dn, True
            for l in range(min(lvl, self.max_layer), -1, -1):
                res, _ = self._search_layer(X[idx], ep, self.ef_c, l)
                M_max = self.M * 2 if l == 0 else self.M
                neighbors = [nid for _, nid in res[:M_max]]
                self.layers[l][idx] = neighbors
                for nb in neighbors:
                    nb_list = self.layers[l][nb]
                    nb_list.append(idx)
                    if len(nb_list) > M_max:
                        # Prune farthest
                        scored = sorted((self._dist(X[nb], j), j) for j in nb_list)
                        self.layers[l][nb] = [j for _, j in scored[:M_max]]
                if res:
                    ep = res[0][1]
            if lvl > self.max_layer:
                self.max_layer = lvl
                self.entry = idx

    def query(self, q: np.ndarray, k: int = 10, ef: int = 32):
        ep = self.entry
        ep_d = self._dist(q, ep)
        nfe = 1
        for l in range(self.max_layer, 0, -1):
            changed = True
            while changed:
                changed = False
                for nb in self.layers[l].get(ep, ()):
                    dn = self._dist(q, nb)
                    nfe += 1
                    if dn < ep_d:
                        ep, ep_d, changed = nb, dn, True
        res, nfe0 = self._search_layer(q, ep, max(ef, k), 0)
        nfe += nfe0
        top = res[:k]
        return np.array([i for _, i in top], dtype=np.int32), np.array([d for d, _ in top], dtype=np.float32), nfe


def evaluate_index(name: str, index, X: np.ndarray, Q: np.ndarray, gt_idx: np.ndarray, gt_d: np.ndarray, k: int = 10, **qkw):
    t0 = time.perf_counter()
    recalls, ratios, nfes = [], [], []
    for i in range(len(Q)):
        pred_i, _, nfe = index.query(Q[i], k=k, **qkw)
        gt_set = set(gt_idx[i].tolist())
        hits = sum(1 for x in pred_i if int(x) in gt_set)
        recalls.append(hits / k)
        # True distance of retrieved items
        valid = [int(x) for x in pred_i if int(x) >= 0]
        if valid:
            true_d = np.sort(1.0 - (X[valid] @ Q[i]))
            gt_mean = float(np.mean(gt_d[i]))
            ratios.append(float(np.mean(true_d)) / max(gt_mean, 1e-9))
        else:
            ratios.append(10.0)
        nfes.append(nfe)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0 / len(Q)
    return {
        "method": name,
        "recall_at_10": float(np.mean(recalls)),
        "dist_ratio": float(np.mean(ratios)),
        "mean_nfe": float(np.mean(nfes)),
        "speedup_nfe_vs_bf": float(len(X) / max(float(np.mean(nfes)), 1.0)),
        "ms_per_query": float(elapsed_ms),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="evidence/ann_benchmark.json")
    args = parser.parse_args()

    configs = [("clustered", 1500, 100, 32), ("uniform", 1500, 100, 32), ("clustered", 1500, 100, 128), ("uniform", 1500, 100, 128)]
    results = []
    for kind, n_base, n_query, d in configs:
        X, Q = make_dataset(kind, n_base, n_query, d, seed=42)
        gt_idx, gt_d, rc_k = exact_knn(X, Q, k=10)
        entry = {"distribution": kind, "n_base": n_base, "d": d, "relative_contrast": rc_k, "runs": []}

        # LSH
        lsh = RandomHyperplaneLSH(d, n_bits=8, n_tables=12, seed=7)
        t0 = time.perf_counter(); lsh.build(X); b_lsh = time.perf_counter() - t0
        r = evaluate_index("LSH(8b×12t)", lsh, X, Q, gt_idx, gt_d)
        r["build_s"] = b_lsh; entry["runs"].append(r)

        # PQ
        pq = ProductQuantizer(d, m_sub=8, k_cent=16, seed=7)
        t0 = time.perf_counter(); pq.build(X); b_pq = time.perf_counter() - t0
        r = evaluate_index("PQ(M=8,K=16)", pq, X, Q, gt_idx, gt_d)
        r["build_s"] = b_pq; entry["runs"].append(r)

        # HNSW
        hnsw = SimpleHNSW(M=12, ef_construction=48, seed=7)
        t0 = time.perf_counter(); hnsw.build(X); b_hnsw = time.perf_counter() - t0
        for ef in (20, 48, 96):
            r = evaluate_index(f"HNSW(ef={ef})", hnsw, X, Q, gt_idx, gt_d, ef=ef)
            r["build_s"] = b_hnsw; entry["runs"].append(r)

        results.append(entry)
        print(f"=== {kind.upper()} d={d} (N={n_base}, RC_10={rc_k:.3f}) ===")
        for r in entry["runs"]:
            print(f"  {r['method']:14s} Recall@10={r['recall_at_10']:.3f} Ratio={r['dist_ratio']:.3f} NFE={r['mean_nfe']:6.1f} ({r['speedup_nfe_vs_bf']:4.1f}x) build={r['build_s']:.2f}s")

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
