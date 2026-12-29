#!/usr/bin/env python3
"""
P12 Exploratory R&D (V3): ANN Recall@10 vs Distance-Eval Budget in 32D Clustered & Uniform Embeddings.
- Fixed V2 reviewer findings: exact N=2500 / 60 queries / 8 seeds spec, separate per-algorithm sub-RNGs,
  LSH projection dot-product cost included in eval budget, and budget-matched parameters (LSH n_bits=8, NSW ef_s=45 with 3 entry points).
"""
import argparse
import heapq
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def gen_clustered(rng: np.random.Generator, n: int = 2500, d: int = 32, n_clusters: int = 12):
    centers = rng.normal(0.0, 2.5, size=(n_clusters, d))
    cid = rng.integers(0, n_clusters, size=n)
    x = centers[cid] + rng.normal(0.0, 0.55, size=(n, d))
    q_cid = rng.integers(0, n_clusters, size=60)
    q = centers[q_cid] + rng.normal(0.0, 0.55, size=(60, d))
    return x.astype(np.float32), q.astype(np.float32)


def gen_uniform(rng: np.random.Generator, n: int = 2500, d: int = 32):
    x = rng.uniform(-1.0, 1.0, size=(n, d)).astype(np.float32)
    q = rng.uniform(-1.0, 1.0, size=(60, d)).astype(np.float32)
    return x, q


def exact_topk(x: np.ndarray, q: np.ndarray, k: int = 10) -> np.ndarray:
    d2 = np.sum((q[:, None, :] - x[None, :, :]) ** 2, axis=2)
    return np.argsort(d2, axis=1)[:, :k]


def eval_ivf(x: np.ndarray, q: np.ndarray, gt: np.ndarray, rng: np.random.Generator, n_clusters: int = 32, n_probe: int = 4, k: int = 10):
    n = len(x)
    centroids = x[rng.choice(n, size=n_clusters, replace=False)].copy()
    for _ in range(10):
        d2 = np.sum((x[:, None, :] - centroids[None, :, :]) ** 2, axis=2)
        labels = np.argmin(d2, axis=1)
        for c in range(n_clusters):
            m = labels == c
            if np.any(m):
                centroids[c] = np.mean(x[m], axis=0)
    lists = [np.where(labels == c)[0] for c in range(n_clusters)]
    recalls, evals = [], []
    for qi in range(len(q)):
        cd2 = np.sum((centroids - q[qi]) ** 2, axis=1)
        probes = np.argsort(cd2)[:n_probe]
        cands = np.concatenate([lists[p] for p in probes if len(lists[p]) > 0])
        evals.append((n_clusters + len(cands)) / n)
        if len(cands) == 0:
            recalls.append(0.0)
            continue
        dists = np.sum((x[cands] - q[qi]) ** 2, axis=1)
        top = cands[np.argsort(dists)[:k]]
        recalls.append(len(set(top.tolist()) & set(gt[qi].tolist())) / k)
    return float(np.mean(recalls)), float(np.mean(evals))


def eval_lsh(x: np.ndarray, q: np.ndarray, gt: np.ndarray, rng: np.random.Generator, n_tables: int = 12, n_bits: int = 8, k: int = 10):
    n, d = x.shape
    mean_x = np.mean(x, axis=0)
    xc = x - mean_x
    qc = q - mean_x
    planes = rng.normal(0.0, 1.0, size=(n_tables, n_bits, d)).astype(np.float32)
    tables = []
    powers = (1 << np.arange(n_bits)).astype(np.int32)
    for t in range(n_tables):
        bits = (xc @ planes[t].T >= 0).astype(np.int32)
        keys = bits @ powers
        buckets: dict[int, list[int]] = {}
        for idx, key in enumerate(keys.tolist()):
            buckets.setdefault(key, []).append(idx)
        tables.append(buckets)
    proj_cost = n_tables * n_bits
    recalls, evals = [], []
    for qi in range(len(q)):
        cand_set = set()
        for t in range(n_tables):
            key = int(((qc[qi] @ planes[t].T >= 0).astype(np.int32)) @ powers)
            cand_set.update(tables[t].get(key, []))
        cands = np.fromiter(cand_set, dtype=np.int32)
        evals.append((proj_cost + len(cands)) / n)
        if len(cands) == 0:
            recalls.append(0.0)
            continue
        dists = np.sum((x[cands] - q[qi]) ** 2, axis=1)
        top = cands[np.argsort(dists)[:k]]
        recalls.append(len(set(top.tolist()) & set(gt[qi].tolist())) / k)
    return float(np.mean(recalls)), float(np.mean(evals))


def build_and_eval_nsw(x: np.ndarray, q: np.ndarray, gt: np.ndarray, rng: np.random.Generator, m_conn: int = 12, ef_c: int = 32, ef_s: int = 45, k: int = 10):
    n = len(x)
    adj: list[list[int]] = [[] for _ in range(n)]

    def search_graph(vec: np.ndarray, entries: list[int], ef: int):
        visited = set(entries)
        cands = []
        res = []
        eval_cnt = 0
        for e in entries:
            d0 = float(np.sum((x[e] - vec) ** 2))
            eval_cnt += 1
            heapq.heappush(cands, (d0, e))
            heapq.heappush(res, (-d0, e))
        while cands:
            dc, cur = heapq.heappop(cands)
            worst = -res[0][0]
            if dc > worst and len(res) >= ef:
                break
            for nb in adj[cur]:
                if nb in visited:
                    continue
                visited.add(nb)
                dn = float(np.sum((x[nb] - vec) ** 2))
                eval_cnt += 1
                if len(res) < ef or dn < -res[0][0]:
                    heapq.heappush(cands, (dn, nb))
                    heapq.heappush(res, (-dn, nb))
                    if len(res) > ef:
                        heapq.heappop(res)
        return sorted([(-d, u) for d, u in res]), eval_cnt

    for i in range(1, n):
        if i <= m_conn:
            nbs = list(range(i))
        else:
            entry = int(rng.integers(0, i))
            found, _ = search_graph(x[i], [entry], ef_c)
            nbs = [u for _, u in found[:m_conn]]
        adj[i] = list(nbs)
        for nb in nbs:
            if len(adj[nb]) < m_conn * 2:
                adj[nb].append(i)

    query_entries = rng.choice(n, size=3, replace=False).tolist()
    recalls, evals = [], []
    for qi in range(len(q)):
        found, ec = search_graph(q[qi], query_entries, ef_s)
        top = [u for _, u in found[:k]]
        evals.append(ec / n)
        recalls.append(len(set(top) & set(gt[qi].tolist())) / k)
    return float(np.mean(recalls)), float(np.mean(evals))


def run_experiment(seeds: int = 8, out_dir: Path | None = None) -> dict:
    methods = ["IVF_Flat", "NSW_Graph", "LSH_RP"]
    store = {reg: {m: {"recall": [], "eval_frac": []} for m in methods} for reg in ["clustered", "uniform"]}

    for s in range(seeds):
        for reg_idx, (reg, gen_fn) in enumerate([("clustered", gen_clustered), ("uniform", gen_uniform)]):
            base = 12000 + s * 100 + reg_idx * 10
            x, q = gen_fn(np.random.default_rng(base))
            gt = exact_topk(x, q, k=10)
            r_ivf, e_ivf = eval_ivf(x, q, gt, np.random.default_rng(base + 1))
            r_nsw, e_nsw = build_and_eval_nsw(x, q, gt, np.random.default_rng(base + 2))
            r_lsh, e_lsh = eval_lsh(x, q, gt, np.random.default_rng(base + 3))
            for m, rv, ev in [("IVF_Flat", r_ivf, e_ivf), ("NSW_Graph", r_nsw, e_nsw), ("LSH_RP", r_lsh, e_lsh)]:
                store[reg][m]["recall"].append(rv)
                store[reg][m]["eval_frac"].append(ev)

    summary = {reg: {} for reg in ["clustered", "uniform"]}
    for reg in ["clustered", "uniform"]:
        for m in methods:
            summary[reg][m] = {
                "mean_recall10": round(float(np.mean(store[reg][m]["recall"])), 4),
                "std_recall10": round(float(np.std(store[reg][m]["recall"], ddof=1)), 4),
                "mean_eval_frac": round(float(np.mean(store[reg][m]["eval_frac"])), 4),
            }

    res = {
        "seeds": seeds,
        "n_vectors": 2500,
        "n_queries": 60,
        "dim": 32,
        "summary": summary,
        "derived_metrics": {
            "h1_ivf_minus_lsh_recall_clustered": round(summary["clustered"]["IVF_Flat"]["mean_recall10"] - summary["clustered"]["LSH_RP"]["mean_recall10"], 4),
            "h1_nsw_minus_lsh_recall_clustered": round(summary["clustered"]["NSW_Graph"]["mean_recall10"] - summary["clustered"]["LSH_RP"]["mean_recall10"], 4),
            "h2_ivf_recall_drop_on_uniform": round(summary["clustered"]["IVF_Flat"]["mean_recall10"] - summary["uniform"]["IVF_Flat"]["mean_recall10"], 4),
        },
    }

    if out_dir is not None:
        (out_dir / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=150)
        colors = ["#2e86c1", "#28b463", "#e67e22"]
        for ax, reg, title in [(axes[0], "clustered", "32D Clustered Embeddings (Recall@10)"), (axes[1], "uniform", "32D Uniform Isotropic (Recall@10)")]:
            means = [summary[reg][m]["mean_recall10"] for m in methods]
            stds = [summary[reg][m]["std_recall10"] for m in methods]
            evals = [summary[reg][m]["mean_eval_frac"] * 100 for m in methods]
            xlabels = [f"{m}\n({ev:.1f}% evals)" for m, ev in zip(methods, evals)]
            bars = ax.bar(xlabels, means, yerr=stds, capsize=5, color=colors, width=0.52)
            ax.set_title(title, fontsize=11)
            ax.set_ylabel("Recall@10 (mean ± SD)")
            ax.set_ylim(0, 1.15)
            ax.grid(axis="y", alpha=0.25)
            for bar, mv, sv in zip(bars, means, stds):
                ax.text(bar.get_x() + bar.get_width() / 2, mv + sv + 0.025, f"{mv:.3f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
        fig.suptitle(f"P12 ANN Recall@10 at Matched Budget: IVF vs NSW vs LSH ({seeds} Seeds, V3)", fontsize=12, fontweight="bold")
        fig.tight_layout()
        fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
        plt.close(fig)
    return res


def run_self_tests() -> int:
    rng = np.random.default_rng(1)
    x, q = gen_clustered(rng, n=300, d=16, n_clusters=6)
    gt = exact_topk(x, q[:10], k=5)
    r_ivf, e_ivf = eval_ivf(x, q[:10], gt, np.random.default_rng(2), n_clusters=10, n_probe=3, k=5)
    assert 0.5 <= r_ivf <= 1.0 and 0.0 < e_ivf <= 1.0
    print(f"ann_lab self-test: PASS (r_ivf={r_ivf:.3f})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=8)
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    res = run_experiment(args.seeds, Path(__file__).resolve().parent)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
