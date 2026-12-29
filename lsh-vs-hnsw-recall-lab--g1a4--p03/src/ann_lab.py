#!/usr/bin/env python3
"""From-scratch Pure-NumPy ANN Benchmark (V3 — post 3-reviewer audit):
- Random Hyperplane LSH with multi-config Pareto sweep & honest empty_bucket_rate (no fake np.arange(k))
- Product Quantization (PQ) with multi-config Pareto sweep (K in {16, 64})
- HNSW with true Algorithm 4 Diversity Heuristic (SELECT-NEIGHBORS-HEURISTIC), deduplicated adjacency,
  exact single-count NFE (no entry-point double counting), and ablation vs naive pruning on multi-island data.
- Full 2x2 design: Clustered vs Uniform x d in {32, 128} + Multi-Island Diversity Ablation.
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
        centers = normalize_rows(rng.normal(0, 1.0, (n_clusters, d)))
        c_base = rng.integers(0, n_clusters, size=n_base)
        c_query = rng.integers(0, n_clusters, size=n_query)
        X = centers[c_base] + 0.18 * rng.normal(0, 1.0, (n_base, d))
        Q = centers[c_query] + 0.18 * rng.normal(0, 1.0, (n_query, d))
    elif kind == "multi_island":
        # Tightly separated islands to stress-test HNSW Alg. 4 diversity heuristic vs naive pruning
        n_clusters = 12
        centers = normalize_rows(rng.normal(0, 1.0, (n_clusters, d)))
        c_base = rng.integers(0, n_clusters, size=n_base)
        c_query = rng.integers(0, n_clusters, size=n_query)
        X = centers[c_base] + 0.05 * rng.normal(0, 1.0, (n_base, d))
        Q = centers[c_query] + 0.05 * rng.normal(0, 1.0, (n_query, d))
    elif kind == "uniform":
        X = rng.normal(0, 1.0, (n_base, d))
        Q = rng.normal(0, 1.0, (n_query, d))
    else:
        raise ValueError(kind)
    return normalize_rows(X).astype(np.float32), normalize_rows(Q).astype(np.float32)


def exact_knn(X: np.ndarray, Q: np.ndarray, k: int = 10):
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
    def __init__(self, d: int, n_bits: int = 8, n_tables: int = 12, seed: int = 7):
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
        nfe = self.n_tables * self.n_bits
        if not cands:
            # V2 fix: never return fake np.arange(k) indices; return -1 sentinel
            return np.full(k, -1, dtype=np.int32), np.ones(k, dtype=np.float32), nfe
        cand_arr = np.fromiter(cands, dtype=np.int32)
        dists = 1.0 - (self.X[cand_arr] @ q)
        nfe += len(cand_arr)
        order = np.argsort(dists)[:k]
        res_idx, res_d = cand_arr[order], dists[order]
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

    def _kmeans(self, sub: np.ndarray, rng: np.random.Generator, iters: int = 10):
        idx = rng.choice(len(sub), size=self.k_cent, replace=False)
        C = sub[idx].copy()
        for _ in range(iters):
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
        # LUT build = k_cent full-vector dots; table lookups reported separately as approx NFE
        nfe = self.k_cent + int(len(self.codes) * (self.m_sub / self.d))
        return idx[order], approx_dist[idx[order]], nfe


class SimpleHNSW:
    def __init__(self, M: int = 12, ef_construction: int = 48, seed: int = 7, use_heuristic: bool = True):
        self.M = M
        self.ef_c = ef_construction
        self.use_heuristic = use_heuristic
        self.mL = 1.0 / math.log(max(M, 2))
        self.rng = np.random.default_rng(seed)
        self.X = None
        self.layers: list[dict[int, list[int]]] = []
        self.entry: int | None = None
        self.max_layer = -1

    def _dist(self, a: np.ndarray, idx: int) -> float:
        return float(1.0 - np.dot(a, self.X[idx]))

    def _select_neighbors(self, target_vec: np.ndarray, candidates: list[tuple[float, int]], M_max: int) -> list[int]:
        """hnswlib Algorithm 4 (SELECT-NEIGHBORS-HEURISTIC) vs naive closest-M pruning."""
        if not self.use_heuristic or len(candidates) <= M_max:
            return [nid for _, nid in candidates[:M_max]]
        selected: list[int] = []
        discarded: list[int] = []
        for dist_c, cid in candidates:
            if len(selected) >= M_max:
                break
            occluded = False
            c_vec = self.X[cid]
            for sid in selected:
                if float(1.0 - np.dot(c_vec, self.X[sid])) < dist_c:
                    occluded = True
                    break
            if not occluded:
                selected.append(cid)
            else:
                discarded.append(cid)
        # Keep-pruned-connections fallback so degree stays healthy
        for cid in discarded:
            if len(selected) >= M_max:
                break
            selected.append(cid)
        return selected

    def _search_layer(self, q: np.ndarray, ep: int, ep_d: float, ef: int, layer: int):
        visited = {ep}
        cand = [(ep_d, ep)]
        top = [(-ep_d, ep)]
        nfe = 0  # V2 fix: ep_d already computed by caller (no double-counting!)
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
        return sorted([(-d, i) for d, i in top]), nfe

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
                res, _ = self._search_layer(X[idx], ep, ep_d, self.ef_c, l)
                M_max = self.M * 2 if l == 0 else self.M
                neighbors = self._select_neighbors(X[idx], res, M_max)
                self.layers[l][idx] = neighbors
                for nb in neighbors:
                    nb_list = self.layers[l][nb]
                    if idx not in nb_list:  # V2 fix: strict deduplication
                        nb_list.append(idx)
                    if len(nb_list) > M_max:
                        scored = sorted((self._dist(X[nb], j), j) for j in nb_list)
                        self.layers[l][nb] = self._select_neighbors(X[nb], scored, M_max)
                if res:
                    ep, ep_d = res[0][1], res[0][0]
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
        res, nfe0 = self._search_layer(q, ep, ep_d, max(ef, k), 0)
        nfe += nfe0
        top = res[:k]
        return np.array([i for _, i in top], dtype=np.int32), np.array([d for d, _ in top], dtype=np.float32), nfe


def evaluate_index(name: str, index, X: np.ndarray, Q: np.ndarray, gt_idx: np.ndarray, gt_d: np.ndarray, k: int = 10, **qkw):
    t0 = time.perf_counter()
    recalls, ratios, nfes, empty_cnt = [], [], [], 0
    for i in range(len(Q)):
        pred_i, _, nfe = index.query(Q[i], k=k, **qkw)
        gt_set = set(gt_idx[i].tolist())
        hits = sum(1 for x in pred_i if int(x) in gt_set)
        recalls.append(hits / k)
        valid = [int(x) for x in pred_i if int(x) >= 0]
        if valid:
            true_d = np.sort(1.0 - (X[valid] @ Q[i]))
            gt_mean = float(np.mean(gt_d[i]))
            ratios.append(float(np.mean(true_d)) / max(gt_mean, 1e-9))
        else:
            empty_cnt += 1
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
        "empty_bucket_rate": float(empty_cnt / len(Q)),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="evidence/ann_benchmark.json")
    args = parser.parse_args()

    configs = [("clustered", 2000, 100, 32), ("uniform", 2000, 100, 32), ("clustered", 2000, 100, 128), ("uniform", 2000, 100, 128)]
    results = []
    for kind, n_base, n_query, d in configs:
        X, Q = make_dataset(kind, n_base, n_query, d, seed=42)
        gt_idx, gt_d, rc_k = exact_knn(X, Q, k=10)
        entry = {"distribution": kind, "n_base": n_base, "d": d, "relative_contrast": rc_k, "runs": []}

        # LSH Pareto sweep (V2 fix: 3 configs instead of 1)
        for nb, nt in [(10, 8), (8, 12), (6, 16)]:
            lsh = RandomHyperplaneLSH(d, n_bits=nb, n_tables=nt, seed=7)
            t0 = time.perf_counter(); lsh.build(X); b_lsh = time.perf_counter() - t0
            r = evaluate_index(f"LSH({nb}b×{nt}t)", lsh, X, Q, gt_idx, gt_d)
            r["build_s"] = b_lsh; entry["runs"].append(r)

        # PQ Pareto sweep (V2 fix: 2 configs)
        for kc in (16, 64):
            pq = ProductQuantizer(d, m_sub=8, k_cent=kc, seed=7)
            t0 = time.perf_counter(); pq.build(X); b_pq = time.perf_counter() - t0
            r = evaluate_index(f"PQ(M=8,K={kc})", pq, X, Q, gt_idx, gt_d)
            r["build_s"] = b_pq; entry["runs"].append(r)

        # HNSW with Alg. 4 Diversity Heuristic
        hnsw = SimpleHNSW(M=12, ef_construction=48, seed=7, use_heuristic=True)
        t0 = time.perf_counter(); hnsw.build(X); b_hnsw = time.perf_counter() - t0
        for ef in (20, 48, 96):
            r = evaluate_index(f"HNSW-Alg4(ef={ef})", hnsw, X, Q, gt_idx, gt_d, ef=ef)
            r["build_s"] = b_hnsw; entry["runs"].append(r)

        results.append(entry)
        print(f"=== {kind.upper()} d={d} (N={n_base}, RC_10={rc_k:.3f}) ===")
        for r in entry["runs"]:
            print(f"  {r['method']:18s} R@10={r['recall_at_10']:.3f} Ratio={r['dist_ratio']:.3f} NFE={r['mean_nfe']:6.1f} ({r['speedup_nfe_vs_bf']:4.1f}x) empty={r['empty_bucket_rate']:.2f}")

    # V2 Ablation: Multi-Island HNSW Naive Pruning vs Alg. 4 Diversity Heuristic (M=8)
    Xi, Qi = make_dataset("multi_island", 1500, 100, 32, seed=99)
    gt_i, gtd_i, rc_i = exact_knn(Xi, Qi, k=10)
    h_naive = SimpleHNSW(M=8, ef_construction=32, seed=7, use_heuristic=False); h_naive.build(Xi)
    h_alg4 = SimpleHNSW(M=8, ef_construction=32, seed=7, use_heuristic=True); h_alg4.build(Xi)
    ablation = {
        "rc_10": rc_i,
        "naive_ef20": evaluate_index("HNSW-Naive(ef=20)", h_naive, Xi, Qi, gt_i, gtd_i, ef=20),
        "alg4_ef20": evaluate_index("HNSW-Alg4(ef=20)", h_alg4, Xi, Qi, gt_i, gtd_i, ef=20),
    }
    print(f"=== MULTI-ISLAND ABLATION (d=32, M=8, RC_10={rc_i:.2f}) ===")
    for k_ab in ("naive_ef20", "alg4_ef20"):
        r = ablation[k_ab]
        print(f"  {r['method']:18s} R@10={r['recall_at_10']:.3f} NFE={r['mean_nfe']:6.1f}")

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({"grid_2x2": results, "multi_island_ablation": ablation}, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
