#!/usr/bin/env python3
"""
Batch 87 P13 Exploratory R&D:
3-Opt vs 2-Opt vs Or-Opt vs Nearest-Neighbor for Euclidean TSP (N=36)
across 3 geometric regimes (12 seeds): Uniform, Clustered (4 groups), and Perturbed 6x6 Grid.
"""
import json
import math
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(12))
T_CRIT_DF11 = 2.201


def paired_t_df11(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    d = a - b
    n = len(d)
    mean_d = float(np.mean(d))
    var_d = float(np.var(d, ddof=1))
    if var_d <= 1e-18:
        return {
            "mean_diff": mean_d,
            "sd_diff": 0.0,
            "t_stat": 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9),
            "df": n - 1,
            "significant_p05": bool(abs(mean_d) > 1e-18),
            "deterministic": True,
        }
    sd_d = math.sqrt(var_d)
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {
        "mean_diff": mean_d,
        "sd_diff": sd_d,
        "t_stat": float(t_stat),
        "df": n - 1,
        "significant_p05": bool(abs(t_stat) > T_CRIT_DF11),
        "deterministic": False,
    }


def dist_matrix(pts):
    diff = pts[:, None, :] - pts[None, :, :]
    return np.sqrt(np.sum(diff * diff, axis=-1)).tolist()


def tour_length(tour, D):
    n = len(tour)
    return float(sum(D[tour[i]][tour[(i + 1) % n]] for i in range(n)))


def nearest_neighbor(D, start=0):
    n = len(D)
    unvisited = set(range(n))
    unvisited.remove(start)
    tour = [start]
    curr = start
    while unvisited:
        row = D[curr]
        nxt = min(unvisited, key=lambda j: row[j])
        tour.append(nxt)
        unvisited.remove(nxt)
        curr = nxt
    return tour


def two_opt(tour, D):
    tour = list(tour)
    n = len(tour)
    improved = True
    while improved:
        improved = False
        for i in range(n - 1):
            a, b = tour[i], tour[i + 1]
            dab = D[a][b]
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                c, d = tour[j], tour[(j + 1) % n]
                delta = (D[a][c] + D[b][d]) - (dab + D[c][d])
                if delta < -1e-9:
                    tour[i + 1:j + 1] = reversed(tour[i + 1:j + 1])
                    improved = True
                    break
            if improved:
                break
    return tour


def or_opt(tour, D):
    """Or-Opt: relocate contiguous chains of length 1, 2, or 3 (including reversed)."""
    tour = list(tour)
    n = len(tour)
    improved = True
    while improved:
        improved = False
        for seg_len in (1, 2, 3):
            for i in range(n):
                seg_idxs = [(i + k) % n for k in range(seg_len)]
                seg_set = set(seg_idxs)
                prev_idx = (i - 1) % n
                a = tour[prev_idx]
                s0 = tour[seg_idxs[0]]
                s1 = tour[seg_idxs[-1]]
                b = tour[(i + seg_len) % n]
                rem_gain = D[a][b] - (D[a][s0] + D[s1][b])
                for j in range(n):
                    if j == prev_idx or j in seg_set:
                        continue
                    c = tour[j]
                    d = tour[(j + 1) % n]
                    dcd = D[c][d]
                    add_fwd = D[c][s0] + D[s1][d] - dcd
                    add_rev = D[c][s1] + D[s0][d] - dcd
                    best_add = add_fwd if add_fwd <= add_rev else add_rev
                    if rem_gain + best_add < -1e-9:
                        seg = [tour[idx] for idx in seg_idxs]
                        if add_rev < add_fwd:
                            seg = seg[::-1]
                        rest = [tour[idx] for idx in range(n) if idx not in seg_set]
                        pos = rest.index(c)
                        tour = rest[:pos + 1] + seg + rest[pos + 1:]
                        improved = True
                        break
                if improved:
                    break
            if improved:
                break
    return tour


def three_opt(tour, D):
    """Full 3-Opt checking all 7 non-identity reconnections of 3 removed edges."""
    tour = list(tour)
    n = len(tour)
    improved = True
    while improved:
        improved = False
        for i in range(n - 2):
            a, b = tour[i], tour[i + 1]
            dab = D[a][b]
            Da = D[a]
            Db = D[b]
            for j in range(i + 2, n - 1):
                c, d = tour[j], tour[j + 1]
                dcd = D[c][d]
                Dc = D[c]
                Dd = D[d]
                for k in range(j + 2, n):
                    if i == 0 and k == n - 1:
                        continue
                    e, f = tour[k], tour[(k + 1) % n]
                    base = dab + dcd + D[e][f]
                    c1 = Da[c] + Db[d] + D[e][f]
                    c2 = dab + Dc[e] + Dd[f]
                    c3 = Da[e] + dcd + Db[f]
                    c4 = Da[c] + Db[e] + Dd[f]
                    c5 = Da[d] + D[e][b] + Dc[f]
                    c6 = Da[d] + D[e][c] + Db[f]
                    c7 = Da[e] + Dd[b] + Dc[f]
                    best_cost = c1
                    case = 1
                    for cost, idx in ((c2, 2), (c3, 3), (c4, 4), (c5, 5), (c6, 6), (c7, 7)):
                        if cost < best_cost:
                            best_cost = cost
                            case = idx
                    if best_cost - base < -1e-9:
                        A = tour[:i + 1]
                        B = tour[i + 1:j + 1]
                        C = tour[j + 1:k + 1]
                        E = tour[k + 1:]
                        if case == 1:
                            tour = A + B[::-1] + C + E
                        elif case == 2:
                            tour = A + B + C[::-1] + E
                        elif case == 3:
                            tour = A + (B + C)[::-1] + E
                        elif case == 4:
                            tour = A + B[::-1] + C[::-1] + E
                        elif case == 5:
                            tour = A + C + B + E
                        elif case == 6:
                            tour = A + C + B[::-1] + E
                        elif case == 7:
                            tour = A + C[::-1] + B + E
                        improved = True
                        break
                if improved:
                    break
            if improved:
                break
    return tour


def generate_points(regime, seed):
    rng = np.random.default_rng(3030 + seed * 53)
    if regime == "uniform_n36":
        return rng.uniform(0.0, 100.0, (36, 2))
    elif regime == "clustered_4groups_n36":
        centers = np.array([[20.0, 20.0], [80.0, 20.0], [20.0, 80.0], [80.0, 80.0]])
        pts = [c + rng.normal(0.0, 6.5, (9, 2)) for c in centers]
        return np.vstack(pts)
    elif regime == "grid_6x6_n36":
        xs, ys = np.meshgrid(np.linspace(10, 90, 6), np.linspace(10, 90, 6))
        pts = np.column_stack([xs.ravel(), ys.ravel()])
        return pts + rng.normal(0.0, 0.35, pts.shape)
    raise ValueError(regime)


def run_experiments():
    regimes = ["uniform_n36", "clustered_4groups_n36", "grid_6x6_n36"]
    methods = ["nearest_neighbor", "two_opt", "or_opt", "three_opt"]
    raw = {r: {m: {"length": [], "improv_pct": [], "time_ms": []} for m in methods} for r in regimes}

    for regime in regimes:
        for seed in SEEDS:
            pts = generate_points(regime, seed)
            D = dist_matrix(pts)

            t0 = time.perf_counter()
            t_nn = nearest_neighbor(D, 0)
            ms_nn = (time.perf_counter() - t0) * 1000.0
            len_nn = tour_length(t_nn, D)

            t0 = time.perf_counter()
            t_2 = two_opt(t_nn, D)
            ms_2 = (time.perf_counter() - t0) * 1000.0
            len_2 = tour_length(t_2, D)

            t0 = time.perf_counter()
            t_or = or_opt(t_nn, D)
            ms_or = (time.perf_counter() - t0) * 1000.0
            len_or = tour_length(t_or, D)

            t0 = time.perf_counter()
            t_3 = three_opt(t_nn, D)
            ms_3 = (time.perf_counter() - t0) * 1000.0
            len_3 = tour_length(t_3, D)

            # Sanity check valid Hamiltonian permutations
            for t in (t_nn, t_2, t_or, t_3):
                assert len(t) == 36 and len(set(t)) == 36

            for m, lval, ms in [
                ("nearest_neighbor", len_nn, ms_nn),
                ("two_opt", len_2, ms_2),
                ("or_opt", len_or, ms_or),
                ("three_opt", len_3, ms_3),
            ]:
                raw[regime][m]["length"].append(lval)
                raw[regime][m]["improv_pct"].append(100.0 * (len_nn - lval) / len_nn)
                raw[regime][m]["time_ms"].append(ms)

    summary = {}
    for r in regimes:
        summary[r] = {}
        for m in methods:
            summary[r][m] = {
                k: {"mean": float(np.mean(v)), "sd": float(np.std(v, ddof=1))}
                for k, v in raw[r][m].items()
            }

    tests = {
        "H1_uniform_2opt_minus_3opt_len": paired_t_df11(
            raw["uniform_n36"]["two_opt"]["length"],
            raw["uniform_n36"]["three_opt"]["length"],
        ),
        "H2_clustered_oropt_minus_3opt_len": paired_t_df11(
            raw["clustered_4groups_n36"]["or_opt"]["length"],
            raw["clustered_4groups_n36"]["three_opt"]["length"],
        ),
        "H2b_grid_2opt_minus_3opt_len": paired_t_df11(
            raw["grid_6x6_n36"]["two_opt"]["length"],
            raw["grid_6x6_n36"]["three_opt"]["length"],
        ),
        "H3_uniform_3opt_minus_2opt_time": paired_t_df11(
            raw["uniform_n36"]["three_opt"]["time_ms"],
            raw["uniform_n36"]["two_opt"]["time_ms"],
        ),
    }

    h1_pass = tests["H1_uniform_2opt_minus_3opt_len"]["significant_p05"] and tests["H1_uniform_2opt_minus_3opt_len"]["mean_diff"] > 0
    h2_grid_pass = tests["H2b_grid_2opt_minus_3opt_len"]["significant_p05"] and tests["H2b_grid_2opt_minus_3opt_len"]["mean_diff"] > 0
    speedup_ratio = summary["uniform_n36"]["three_opt"]["time_ms"]["mean"] / max(summary["uniform_n36"]["two_opt"]["time_ms"]["mean"], 1e-6)
    h3_cost_confirmed = tests["H3_uniform_3opt_minus_2opt_time"]["significant_p05"] and speedup_ratio > 5.0

    verdict = "有条件成立" if (h1_pass and h3_cost_confirmed) else ("成立" if h1_pass else "部分成立")

    out = {
        "project": "3opt-vs-2opt-oropt-nearest-neighbor-tsp-lab--gem87j2--p13",
        "seeds": SEEDS,
        "verdict": verdict,
        "hypotheses": {
            "H1": "On uniform 36-city TSP, 3-Opt achieves significantly shorter tours than 2-Opt (df=11, p<0.05).",
            "H2": "On structured (clustered and perturbed 6x6 grid) instances, 3-Opt maintains a measurable tour-length advantage over 2-Opt and Or-Opt.",
            "H3": "3-Opt incurs a >5x runtime overhead vs 2-Opt on N=36 due to O(n^3) triple-edge search, creating a sharp quality-vs-latency trade-off.",
        },
        "hypothesis_outcomes": {
            "H1_pass": h1_pass,
            "H2_grid_pass": h2_grid_pass,
            "H3_runtime_penalty_confirmed": h3_cost_confirmed,
            "uniform_3opt_over_2opt_time_ratio": round(speedup_ratio, 2),
        },
        "tests": tests,
        "summary": summary,
    }
    Path("results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    make_plot(summary)
    print(json.dumps({
        "verdict": verdict,
        "H1_len_diff": round(tests["H1_uniform_2opt_minus_3opt_len"]["mean_diff"], 2),
        "H1_t": round(tests["H1_uniform_2opt_minus_3opt_len"]["t_stat"], 2),
        "H2_grid_diff": round(tests["H2b_grid_2opt_minus_3opt_len"]["mean_diff"], 2),
        "H2_grid_t": round(tests["H2b_grid_2opt_minus_3opt_len"]["t_stat"], 2),
        "time_ratio_3opt_2opt": round(speedup_ratio, 2),
        "unif_improv_2opt": round(summary["uniform_n36"]["two_opt"]["improv_pct"]["mean"], 2),
        "unif_improv_oropt": round(summary["uniform_n36"]["or_opt"]["improv_pct"]["mean"], 2),
        "unif_improv_3opt": round(summary["uniform_n36"]["three_opt"]["improv_pct"]["mean"], 2),
    }, ensure_ascii=False))


def make_plot(summary):
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=150)
    fig.patch.set_facecolor("white")

    regimes = ["uniform_n36", "clustered_4groups_n36", "grid_6x6_n36"]
    r_labels = ["Uniform\n(N=36)", "Clustered\n(4×9)", "Perturbed Grid\n(6×6)"]
    ls_methods = [("two_opt", "2-Opt", "#f59e0b"),
                  ("or_opt", "Or-Opt", "#10b981"),
                  ("three_opt", "3-Opt", "#2563eb")]
    x = np.arange(len(regimes))
    w = 0.25

    # Panel 1: Improvement % over Nearest-Neighbor
    ax = axes[0]
    for idx, (m, lbl, col) in enumerate(ls_methods):
        means = [summary[r][m]["improv_pct"]["mean"] for r in regimes]
        sds = [summary[r][m]["improv_pct"]["sd"] for r in regimes]
        bars = ax.bar(x + (idx - 1) * w, means, w, yerr=sds, capsize=3, label=lbl, color=col, alpha=0.88)
        for b, val, sd in zip(bars, means, sds):
            ax.text(b.get_x() + b.get_width() / 2, val + sd + 0.4, f"{val:.1f}%", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=9)
    ax.set_ylabel("Tour Length Reduction vs NN (%)", fontsize=9.5)
    ax.set_title("A. Tour Quality Gain Over Nearest-Neighbor (12 Seeds)", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, max(summary[r]["three_opt"]["improv_pct"]["mean"] + summary[r]["three_opt"]["improv_pct"]["sd"] for r in regimes) * 1.28)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.legend(fontsize=8.2, loc="upper left", frameon=True)

    # Panel 2: Wall-Clock Runtime (ms, log scale)
    ax = axes[1]
    all_m = [("nearest_neighbor", "Nearest-Neighbor", "#6b7280"),
             ("two_opt", "2-Opt", "#f59e0b"),
             ("or_opt", "Or-Opt", "#10b981"),
             ("three_opt", "3-Opt", "#2563eb")]
    w4 = 0.19
    for idx, (m, lbl, col) in enumerate(all_m):
        means = [max(summary[r][m]["time_ms"]["mean"], 0.01) for r in regimes]
        ax.bar(x + (idx - 1.5) * w4, means, w4, label=lbl, color=col, alpha=0.88)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=9)
    ax.set_ylabel("Mean Runtime (ms, log scale)", fontsize=9.5)
    ax.set_title("B. Runtime Cost Comparison Across Regimes", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0.015, 40.0)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.legend(fontsize=7.8, loc="upper left", frameon=True)

    # Panel 3: Pareto Frontier (Uniform N=36 + Clustered + Grid)
    ax = axes[2]
    markers = {"uniform_n36": "o", "clustered_4groups_n36": "s", "grid_6x6_n36": "^"}
    r_short = {"uniform_n36": "Uniform", "clustered_4groups_n36": "Clustered", "grid_6x6_n36": "Grid"}
    for m, lbl, col in ls_methods:
        xs_m = [summary[r][m]["time_ms"]["mean"] for r in regimes]
        ys_m = [summary[r][m]["improv_pct"]["mean"] for r in regimes]
        for r, xv, yv in zip(regimes, xs_m, ys_m):
            ax.scatter(xv, yv, color=col, marker=markers[r], s=75, alpha=0.9, edgecolors="#111827", linewidths=0.7)
        ax.scatter([], [], color=col, marker="o", s=60, label=lbl)
    for r in regimes:
        ax.scatter([], [], color="#4b5563", marker=markers[r], s=55, label=f"Regime: {r_short[r]}")
    ax.set_xscale("log")
    ax.set_xlabel("Mean Runtime (ms, log scale)", fontsize=9.5)
    ax.set_ylabel("Tour Length Reduction vs NN (%)", fontsize=9.5)
    ax.set_title("C. Quality vs Runtime Trade-off (All Regimes)", fontsize=10.5, fontweight="bold")
    ax.grid(True, alpha=0.3, linestyle="--")
    ax.set_ylim(8.4, 18.0)
    ax.legend(fontsize=7.5, loc="center left", bbox_to_anchor=(0.02, 0.42), ncol=1, frameon=True)

    fig.suptitle("Batch 87 P13: 3-Opt vs 2-Opt, Or-Opt & Nearest-Neighbor TSP Local Search", fontsize=12, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig("benchmark_plot.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    run_experiments()
