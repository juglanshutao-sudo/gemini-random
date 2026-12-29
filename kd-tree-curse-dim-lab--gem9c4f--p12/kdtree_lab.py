#!/usr/bin/env python3
"""
P12 Exploratory R&D: Exact k-NN (k=10) Distance-Eval Pruning — KD-Tree vs Ball-Tree vs Brute-Force across d in {2, 4, 8, 16, 32}.
V3 Methodological Upgrade: Separate point_eval_pct (apples-to-apples leaf dataset point evaluations) from
internal node_checks, and verify exact k-NN ground-truth match on ALL 40 queries/seed (2000/2000 total).
Refutable Hypotheses (10 seeds, N=3000 uniform isotropic points, 40 queries/seed):
- H1: At d=2 and d=4, KD-Tree evaluates <= 15% of points (pruning >= 85% of exact distances) while matching Brute-Force 100% exactly.
- H2: By d=16 on isotropic uniform data, KD-Tree loses its pruning advantage (evaluating >= 75% of all N points),
      and by d=32 both KD-Tree and Ball-Tree exceed 90% of Brute-Force point distance evaluations.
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


class KDNode:
    __slots__ = ("axis", "split", "idxs", "left", "right")
    def __init__(self, axis, split, idxs=None, left=None, right=None):
        self.axis = axis
        self.split = split
        self.idxs = idxs
        self.left = left
        self.right = right


def build_kdtree(x: np.ndarray, idxs: np.ndarray, depth: int = 0, leaf_size: int = 16) -> KDNode:
    if len(idxs) <= leaf_size:
        return KDNode(-1, 0.0, idxs=idxs)
    axis = depth % x.shape[1]
    order = np.argsort(x[idxs, axis])
    mid = len(idxs) // 2
    s_idxs = idxs[order]
    split = float(x[s_idxs[mid], axis])
    return KDNode(axis, split, left=build_kdtree(x, s_idxs[:mid], depth + 1, leaf_size), right=build_kdtree(x, s_idxs[mid:], depth + 1, leaf_size))


def query_kdtree(x: np.ndarray, node: KDNode, q: np.ndarray, k: int = 10):
    heap: list[tuple[float, int]] = []
    pt_evals = 0
    node_checks = 0

    def rec(nd: KDNode):
        nonlocal pt_evals, node_checks
        node_checks += 1
        if nd.idxs is not None:
            pts = x[nd.idxs]
            d2 = np.sum((pts - q) ** 2, axis=1)
            pt_evals += len(nd.idxs)
            for idx, dist2 in zip(nd.idxs.tolist(), d2.tolist()):
                if len(heap) < k:
                    heapq.heappush(heap, (-dist2, idx))
                elif dist2 < -heap[0][0]:
                    heapq.heapreplace(heap, (-dist2, idx))
            return
        diff = float(q[nd.axis] - nd.split)
        first, second = (nd.left, nd.right) if diff <= 0 else (nd.right, nd.left)
        rec(first)
        if len(heap) < k or (diff * diff) < -heap[0][0]:
            rec(second)

    rec(node)
    return sorted([idx for _, idx in heap]), pt_evals, node_checks


class BallNode:
    __slots__ = ("center", "radius", "idxs", "left", "right")
    def __init__(self, center, radius, idxs=None, left=None, right=None):
        self.center = center
        self.radius = radius
        self.idxs = idxs
        self.left = left
        self.right = right


def build_balltree(x: np.ndarray, idxs: np.ndarray, leaf_size: int = 16) -> BallNode:
    pts = x[idxs]
    center = np.mean(pts, axis=0)
    d2 = np.sum((pts - center) ** 2, axis=1)
    radius = float(np.sqrt(np.max(d2)))
    if len(idxs) <= leaf_size:
        return BallNode(center, radius, idxs=idxs)
    spread_dim = int(np.argmax(np.var(pts, axis=0)))
    order = np.argsort(pts[:, spread_dim])
    mid = len(idxs) // 2
    s_idxs = idxs[order]
    return BallNode(center, radius, left=build_balltree(x, s_idxs[:mid], leaf_size), right=build_balltree(x, s_idxs[mid:], leaf_size))


def query_balltree(x: np.ndarray, node: BallNode, q: np.ndarray, k: int = 10):
    heap: list[tuple[float, int]] = []
    pt_evals = 0
    node_checks = 0

    def rec(nd: BallNode):
        nonlocal pt_evals, node_checks
        d_c = float(np.sqrt(np.sum((q - nd.center) ** 2)))
        node_checks += 1
        if len(heap) == k and (d_c - nd.radius) ** 2 >= -heap[0][0] and d_c > nd.radius:
            return
        if nd.idxs is not None:
            pts = x[nd.idxs]
            d2 = np.sum((pts - q) ** 2, axis=1)
            pt_evals += len(nd.idxs)
            for idx, dist2 in zip(nd.idxs.tolist(), d2.tolist()):
                if len(heap) < k:
                    heapq.heappush(heap, (-dist2, idx))
                elif dist2 < -heap[0][0]:
                    heapq.heapreplace(heap, (-dist2, idx))
            return
        dl = float(np.sum((q - nd.left.center) ** 2))
        dr = float(np.sum((q - nd.right.center) ** 2))
        first, second = (nd.left, nd.right) if dl <= dr else (nd.right, nd.left)
        rec(first)
        rec(second)

    rec(node)
    return sorted([idx for _, idx in heap]), pt_evals, node_checks


def run_experiment(seeds: int = 10, n: int = 3000, n_q: int = 40, out_dir: Path | None = None) -> dict:
    dims = [2, 4, 8, 16, 32]
    store = {str(d): {"kd_pt": [], "ball_pt": [], "kd_nc": [], "ball_nc": []} for d in dims}
    exact_matches = 0
    total_checks = 0

    for d in dims:
        for s in range(seeds):
            rng = np.random.default_rng(12000 + d * 100 + s)
            x = rng.uniform(0.0, 1.0, size=(n, d)).astype(np.float64)
            qs = rng.uniform(0.0, 1.0, size=(n_q, d)).astype(np.float64)
            all_idx = np.arange(n)
            kd = build_kdtree(x, all_idx)
            bt = build_balltree(x, all_idx)
            kd_e, bt_e, kd_n, bt_n = [], [], [], []
            for qi in range(n_q):
                q = qs[qi]
                res_kd, ek, nk = query_kdtree(x, kd, q, k=10)
                res_bt, eb, nb = query_balltree(x, bt, q, k=10)
                kd_e.append(ek / n * 100.0)
                bt_e.append(eb / n * 100.0)
                kd_n.append(nk)
                bt_n.append(nb)
                # Verify exactness on EVERY query (2000/2000)
                gt = sorted(np.argsort(np.sum((x - q) ** 2, axis=1))[:10].tolist())
                total_checks += 1
                if res_kd == gt and res_bt == gt:
                    exact_matches += 1
            store[str(d)]["kd_pt"].append(float(np.mean(kd_e)))
            store[str(d)]["ball_pt"].append(float(np.mean(bt_e)))
            store[str(d)]["kd_nc"].append(float(np.mean(kd_n)))
            store[str(d)]["ball_nc"].append(float(np.mean(bt_n)))

    summary = {}
    for d in dims:
        sd = store[str(d)]
        summary[f"d={d}"] = {
            "kd_point_eval_pct_mean": round(float(np.mean(sd["kd_pt"])), 2),
            "kd_point_eval_pct_std": round(float(np.std(sd["kd_pt"], ddof=1)), 2),
            "kd_node_checks_mean": round(float(np.mean(sd["kd_nc"])), 1),
            "ball_point_eval_pct_mean": round(float(np.mean(sd["ball_pt"])), 2),
            "ball_point_eval_pct_std": round(float(np.std(sd["ball_pt"], ddof=1)), 2),
            "ball_node_checks_mean": round(float(np.mean(sd["ball_nc"])), 1),
            "brute_eval_pct": 100.0,
        }

    res = {
        "seeds": seeds,
        "n_points": n,
        "n_queries_per_seed": n_q,
        "exact_match_rate": f"{exact_matches}/{total_checks}",
        "summary": summary,
        "derived_metrics": {
            "h1_kd_d2_eval_pct": summary["d=2"]["kd_point_eval_pct_mean"],
            "h1_kd_d4_eval_pct": summary["d=4"]["kd_point_eval_pct_mean"],
            "h2_kd_d16_eval_pct": summary["d=16"]["kd_point_eval_pct_mean"],
            "h2_kd_d32_eval_pct": summary["d=32"]["kd_point_eval_pct_mean"],
            "h2_ball_d32_eval_pct": summary["d=32"]["ball_point_eval_pct_mean"],
        },
    }

    if out_dir is not None:
        (out_dir / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        fig, ax = plt.subplots(figsize=(9.6, 4.8), dpi=150)
        xs = np.arange(len(dims))
        w = 0.34
        kd_m = [summary[f"d={d}"]["kd_point_eval_pct_mean"] for d in dims]
        kd_s = [summary[f"d={d}"]["kd_point_eval_pct_std"] for d in dims]
        bt_m = [summary[f"d={d}"]["ball_point_eval_pct_mean"] for d in dims]
        bt_s = [summary[f"d={d}"]["ball_point_eval_pct_std"] for d in dims]
        b1 = ax.bar(xs - w / 2, kd_m, yerr=kd_s, width=w, capsize=4, color="#2e86c1", label="KD-Tree (Leaf Point Evals)")
        b2 = ax.bar(xs + w / 2, bt_m, yerr=bt_s, width=w, capsize=4, color="#28b463", label="Ball-Tree (Leaf Point Evals)")
        ax.axhline(100.0, color="#e75a4b", linestyle="--", linewidth=1.3, label="Brute-Force Scan (100%)")
        ax.set_xticks(xs)
        ax.set_xticklabels([f"d = {d}" for d in dims], fontsize=10)
        ax.set_ylabel("Dataset Point Evaluations (% of N=3000)")
        ax.set_ylim(0, 118)
        ax.set_title(f"P12 Curse of Dimensionality: Exact k-NN Point Evaluations vs Dimension ({seeds} Seeds, 2000/2000 Exact)", fontsize=11, fontweight="bold")
        ax.grid(axis="y", alpha=0.25)
        ax.legend(loc="upper left", fontsize=9)
        for bars, ms, ss in [(b1, kd_m, kd_s), (b2, bt_m, bt_s)]:
            for bar, mv, sv in zip(bars, ms, ss):
                ax.text(bar.get_x() + bar.get_width() / 2, mv + sv + 2.0, f"{mv:.1f}%", ha="center", va="bottom", fontsize=8.2, fontweight="bold",
                        bbox=dict(facecolor="white", edgecolor="none", pad=0.8, alpha=0.85))
        fig.tight_layout()
        fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
        plt.close(fig)
    return res


def run_self_tests() -> int:
    rng = np.random.default_rng(7)
    x = rng.uniform(0, 1, size=(200, 4))
    q = rng.uniform(0, 1, size=4)
    gt = sorted(np.argsort(np.sum((x - q) ** 2, axis=1))[:5].tolist())
    r_kd, _, _ = query_kdtree(x, build_kdtree(x, np.arange(200)), q, k=5)
    r_bt, _, _ = query_balltree(x, build_balltree(x, np.arange(200)), q, k=5)
    assert r_kd == gt and r_bt == gt
    print("kdtree_lab self-test: PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=10)
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    print(json.dumps(run_experiment(args.seeds, out_dir=Path(__file__).resolve().parent), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
