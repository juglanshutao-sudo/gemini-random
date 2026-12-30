#!/usr/bin/env python3
"""Exploratory R&D Lab (P12): PageRank Iterative Solvers — Power Iteration vs Gauss-Seidel vs Aitken-Extrapolated Power.

Preregistered Hypotheses:
- H1 (Convergence Acceleration at α=0.85): Across 12 directed preferential-attachment web graphs (N=600),
  Gauss-Seidel PageRank reaches L1 residual <= 1e-8 in >= 35% fewer iterations than standard Power Iteration
  while matching the stationary vector within L1 <= 1e-7.
- H2 (High-Damping Stress α=0.95): Raising damping from α=0.85 to α=0.95 increases Power Iteration count
  by >= 2.5x, while Gauss-Seidel retains >= 40% iteration savings over Power Iteration.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def make_directed_web_graph(n: int, rng: np.random.Generator, m_links: int = 4) -> list[list[int]]:
    """Directed preferential-attachment graph with realistic dangling nodes (~5%)."""
    in_deg = np.ones(n, dtype=float)
    out_adj: list[list[int]] = [[] for _ in range(n)]
    for u in range(n):
        if rng.random() < 0.05:
            continue  # dangling node
        probs = in_deg / in_deg.sum()
        targets = rng.choice(n, size=m_links, replace=False, p=probs)
        for v in targets:
            if v != u:
                out_adj[u].append(int(v))
                in_deg[v] += 1.0
    return out_adj


def build_in_adj(out_adj: list[list[int]]) -> tuple[list[list[tuple[int, float]]], list[int]]:
    n = len(out_adj)
    in_adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    dangling: list[int] = []
    for u, nbrs in enumerate(out_adj):
        if not nbrs:
            dangling.append(u)
        else:
            w = 1.0 / len(nbrs)
            for v in nbrs:
                in_adj[v].append((u, w))
    return in_adj, dangling


def pagerank_operator(r: np.ndarray, in_adj, dangling, n: int, alpha: float) -> np.ndarray:
    """Apply one exact synchronous PageRank operator T(r)."""
    base = (1.0 - alpha) / n
    dsum = sum(r[u] for u in dangling)
    r_new = np.full(n, base + alpha * dsum / n)
    for v in range(n):
        acc = 0.0
        for u, w in in_adj[v]:
            acc += r[u] * w
        r_new[v] += alpha * acc
    return r_new


def operator_residual_l1(r: np.ndarray, in_adj, dangling, n: int, alpha: float) -> float:
    """True operator L1 residual ||T(r) - r||_1 used uniformly across all solvers."""
    return float(np.abs(pagerank_operator(r, in_adj, dangling, n, alpha) - r).sum())


def pagerank_power(in_adj, dangling, n: int, alpha: float, tol: float = 1e-8, max_iter: int = 1000) -> tuple[np.ndarray, int]:
    r = np.full(n, 1.0 / n)
    for it in range(1, max_iter + 1):
        r_new = pagerank_operator(r, in_adj, dangling, n, alpha)
        if float(np.abs(r_new - r).sum()) <= tol:
            return r_new, it
        r = r_new
    return r, max_iter


def pagerank_gauss_seidel(in_adj, dangling, n: int, alpha: float, tol: float = 1e-8, max_iter: int = 1000) -> tuple[np.ndarray, int]:
    r = np.full(n, 1.0 / n)
    base = (1.0 - alpha) / n
    for it in range(1, max_iter + 1):
        dsum = sum(r[u] for u in dangling)
        dterm = base + alpha * dsum / n
        for v in range(n):
            acc = 0.0
            for u, w in in_adj[v]:
                acc += r[u] * w
            r[v] = dterm + alpha * acc
        r /= r.sum()
        # Uniform stopping criterion: true operator residual ||T(r) - r||_1 <= tol
        if operator_residual_l1(r, in_adj, dangling, n, alpha) <= tol:
            return r, it
    return r, max_iter


def pagerank_aitken(in_adj, dangling, n: int, alpha: float, tol: float = 1e-8, max_iter: int = 1000) -> tuple[np.ndarray, int]:
    """Power iteration with periodic Aitken-style quadratic extrapolation every 5 steps."""
    r = np.full(n, 1.0 / n)
    hist: list[np.ndarray] = []
    for it in range(1, max_iter + 1):
        r_new = pagerank_operator(r, in_adj, dangling, n, alpha)
        if float(np.abs(r_new - r).sum()) <= tol:
            return r_new, it
        hist.append(r_new)
        if len(hist) >= 3 and it % 5 == 0:
            x0, x1, x2 = hist[-3], hist[-2], hist[-1]
            d1 = x1 - x0
            d2 = x2 - x1
            d1_norm2 = float(np.dot(d1, d1))
            if d1_norm2 > 1e-28:
                lam = float(np.dot(d2, d1)) / d1_norm2
                if 0.05 < lam < 0.98:
                    extrap = x2 + (lam / (1.0 - lam)) * d2
                    if np.all(extrap >= 0.0):
                        extrap = extrap / extrap.sum()
                        if operator_residual_l1(extrap, in_adj, dangling, n, alpha) < float(np.abs(r_new - r).sum()):
                            r_new = extrap
                            hist.clear()
                            if operator_residual_l1(r_new, in_adj, dangling, n, alpha) <= tol:
                                return r_new, it
        r = r_new
    return r, max_iter


def run_experiment(n_seeds: int = 12) -> dict:
    n = 600
    alphas = [0.85, 0.95]
    methods = ["Power_Iter", "Gauss_Seidel", "Aitken_Power"]
    raw_it = {str(a): {m: [] for m in methods} for a in alphas}
    max_l1_diff = 0.0

    for seed in range(n_seeds):
        rng = np.random.default_rng(1212 + seed)
        out_adj = make_directed_web_graph(n, rng, m_links=4)
        in_adj, dangling = build_in_adj(out_adj)
        for a in alphas:
            rp, itp = pagerank_power(in_adj, dangling, n, a)
            rg, itg = pagerank_gauss_seidel(in_adj, dangling, n, a)
            ra, ita = pagerank_aitken(in_adj, dangling, n, a)
            max_l1_diff = max(max_l1_diff, float(np.abs(rp - rg).sum()), float(np.abs(rp - ra).sum()))
            raw_it[str(a)]["Power_Iter"].append(itp)
            raw_it[str(a)]["Gauss_Seidel"].append(itg)
            raw_it[str(a)]["Aitken_Power"].append(ita)

    summary: dict = {"config": {"n_seeds": n_seeds, "N": n, "alphas": alphas, "tol": 1e-8, "stopping": "true_operator_L1_residual"}, "alphas": {}}
    for a in alphas:
        summary["alphas"][str(a)] = {
            m: {
                "mean_iters": round(float(np.mean(raw_it[str(a)][m])), 2),
                "std_iters": round(float(np.std(raw_it[str(a)][m], ddof=1)), 2),
            }
            for m in methods
        }

    p85 = summary["alphas"]["0.85"]["Power_Iter"]["mean_iters"]
    g85 = summary["alphas"]["0.85"]["Gauss_Seidel"]["mean_iters"]
    a85 = summary["alphas"]["0.85"]["Aitken_Power"]["mean_iters"]
    p95 = summary["alphas"]["0.95"]["Power_Iter"]["mean_iters"]
    g95 = summary["alphas"]["0.95"]["Gauss_Seidel"]["mean_iters"]
    a95 = summary["alphas"]["0.95"]["Aitken_Power"]["mean_iters"]

    summary["derived"] = {
        "h1_gs_iter_cut_at_085_pct": round((1.0 - g85 / p85) * 100.0, 2),
        "h1_aitken_iter_cut_at_085_pct": round((1.0 - a85 / p85) * 100.0, 2),
        "h1_max_stationary_l1_diff": float(f"{max_l1_diff:.2e}"),
        "h2_power_095_over_085_ratio": round(p95 / p85, 2),
        "h2_gs_iter_cut_at_095_pct": round((1.0 - g95 / p95) * 100.0, 2),
        "h2_aitken_iter_cut_at_095_pct": round((1.0 - a95 / p95) * 100.0, 2),
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    alphas = ["0.85", "0.95"]
    labels = ["Standard Damping\n(α = 0.85)", "High Damping\n(α = 0.95)"]
    methods = [
        ("Power_Iter", "#dc2626", "Power Iteration"),
        ("Aitken_Power", "#f59e0b", "Aitken-Extrapolated Power"),
        ("Gauss_Seidel", "#2563eb", "Gauss-Seidel"),
    ]
    x = np.arange(len(alphas))
    w = 0.25
    fig, ax = plt.subplots(figsize=(8.8, 4.8), dpi=140)
    max_y = 0.0
    for idx, (m, col, lbl) in enumerate(methods):
        ys = [summary["alphas"][a][m]["mean_iters"] for a in alphas]
        es = [summary["alphas"][a][m]["std_iters"] for a in alphas]
        max_y = max(max_y, max(y + e for y, e in zip(ys, es)))
        bars = ax.bar(x + (idx - 1) * w, ys, w, yerr=es, capsize=3, color=col, label=lbl)
        for b, y, e in zip(bars, ys, es):
            ax.text(b.get_x() + b.get_width() / 2.0, y + e + max(0.8, max_y * 0.02), f"{y:.1f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax.set_ylim(0, max_y * 1.28)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Iterations to True Operator L1 Residual ≤ 1e-8")
    ax.set_title("PageRank Solver Convergence: Power vs Aitken vs Gauss-Seidel (N=600, 12 Seeds)", fontsize=10.2, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(fontsize=8.5, loc="upper left")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(0)
    in_adj, dang = build_in_adj(make_directed_web_graph(120, rng))
    rp, itp = pagerank_power(in_adj, dang, 120, 0.85)
    rg, itg = pagerank_gauss_seidel(in_adj, dang, 120, 0.85)
    ra, ita = pagerank_aitken(in_adj, dang, 120, 0.85)
    assert float(np.abs(rp - rg).sum()) < 1e-6 and float(np.abs(rp - ra).sum()) < 1e-6 and itg < itp
    print(f"pagerank_lab self-test: PASS (Power={itp}, Aitken={ita}, Gauss-Seidel={itg} iters, L1 diff={float(np.abs(rp-rg).sum()):.2e})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
