#!/usr/bin/env python3
"""12-seed Exploratory R&D: Euclidean TSP Nearest Neighbor vs 2-Opt vs Simulated Annealing (V3)."""
import argparse, gc, json, math, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(2411, 2423))

def gen_points(n, mode, rng):
    if mode == "uniform":
        return [(rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(n)]
    centers = [(20, 20), (20, 80), (80, 20), (80, 80)]
    pts = []
    for i in range(n):
        cx, cy = centers[i % len(centers)]
        pts.append((cx + rng.gauss(0, 6.0), cy + rng.gauss(0, 6.0)))
    return pts

def dist_mat(pts):
    n = len(pts)
    return [[math.hypot(pts[i][0]-pts[j][0], pts[i][1]-pts[j][1]) for j in range(n)] for i in range(n)]

def tour_len(tour, dm):
    n = len(tour)
    return sum(dm[tour[i]][tour[(i+1)%n]] for i in range(n))

def nearest_neighbor(dm):
    n = len(dm)
    vis = [False]*n
    tour = [0]
    vis[0] = True
    for _ in range(n-1):
        u = tour[-1]
        nxt = min((v for v in range(n) if not vis[v]), key=lambda v: dm[u][v])
        tour.append(nxt)
        vis[nxt] = True
    return tour

def two_opt(tour, dm):
    t = tour[:]
    n = len(t)
    improved = True
    while improved:
        improved = False
        for i in range(n - 1):
            a, b = t[i], t[i+1]
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                c, d = t[j], t[(j+1)%n]
                if dm[a][c] + dm[b][d] + 1e-9 < dm[a][b] + dm[c][d]:
                    t[i+1:j+1] = reversed(t[i+1:j+1])
                    improved = True
                    b = t[i+1]
    return t

def sim_annealing(tour, dm, rng, steps=4500):
    t = tour[:]
    n = len(t)
    cur = tour_len(t, dm)
    best = t[:]
    best_len = cur
    temp = 25.0
    cooling = 0.9988
    for step in range(steps):
        i = rng.randrange(0, n - 2)
        j = rng.randrange(i + 2, n)
        if i == 0 and j == n - 1:
            continue
        a, b = t[i], t[i+1]
        c, d = t[j], t[(j+1)%n]
        delta = (dm[a][c] + dm[b][d]) - (dm[a][b] + dm[c][d])
        if delta < 0 or rng.random() < math.exp(-delta / max(temp, 1e-6)):
            t[i+1:j+1] = reversed(t[i+1:j+1])
            cur += delta
            if step % 500 == 0:
                cur = tour_len(t, dm)  # eliminate floating-point drift
            if cur < best_len:
                best_len = tour_len(t, dm)
                best = t[:]
        temp *= cooling
    return best

def self_test():
    rng = random.Random(42)
    pts = gen_points(15, "uniform", rng)
    dm = dist_mat(pts)
    t_nn = nearest_neighbor(dm)
    t_2o = two_opt(t_nn, dm)
    t_sa = sim_annealing(t_nn, dm, random.Random(43), steps=1000)
    for t in (t_nn, t_2o, t_sa):
        assert sorted(t) == list(range(15))
    assert tour_len(t_2o, dm) <= tour_len(t_nn, dm) + 1e-9
    print("[PASS] P11 TSP V3 self-test passed")

def run_experiment():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    n = 40
    dm_w = dist_mat(gen_points(20, "uniform", random.Random(1)))
    _ = two_opt(nearest_neighbor(dm_w), dm_w)

    modes = ["uniform", "clustered"]
    summary = {}
    for mode in modes:
        res = {k: {"len": [], "ms": []} for k in ("NN", "2-Opt", "SimAnneal")}
        for s in SEEDS:
            rng = random.Random(s)
            pts = gen_points(n, mode, rng)
            dm = dist_mat(pts)

            gc.collect()
            t0 = time.perf_counter()
            t_nn = nearest_neighbor(dm)
            res["NN"]["ms"].append((time.perf_counter() - t0) * 1000)
            res["NN"]["len"].append(tour_len(t_nn, dm))

            gc.collect()
            t0 = time.perf_counter()
            t_2o = two_opt(t_nn, dm)
            res["2-Opt"]["ms"].append((time.perf_counter() - t0) * 1000)
            res["2-Opt"]["len"].append(tour_len(t_2o, dm))

            sa_rng = random.Random(s + 9999)
            gc.collect()
            t0 = time.perf_counter()
            t_sa = sim_annealing(t_nn, dm, sa_rng, steps=4500)
            res["SimAnneal"]["ms"].append((time.perf_counter() - t0) * 1000)
            res["SimAnneal"]["len"].append(tour_len(t_sa, dm))

        summary[mode] = {
            k: {
                "mean_len": round(statistics.mean(v["len"]), 3),
                "std_len": round(statistics.stdev(v["len"]), 3),
                "mean_ms": round(statistics.mean(v["ms"]), 3),
                "std_ms": round(statistics.stdev(v["ms"]), 3),
            } for k, v in res.items()
        }

    u_2o_imp = (summary["uniform"]["NN"]["mean_len"] - summary["uniform"]["2-Opt"]["mean_len"]) / summary["uniform"]["NN"]["mean_len"] * 100
    c_2o_imp = (summary["clustered"]["NN"]["mean_len"] - summary["clustered"]["2-Opt"]["mean_len"]) / summary["clustered"]["NN"]["mean_len"] * 100
    u_sa_vs_2o = (summary["uniform"]["2-Opt"]["mean_len"] - summary["uniform"]["SimAnneal"]["mean_len"]) / summary["uniform"]["2-Opt"]["mean_len"] * 100
    c_sa_vs_2o = (summary["clustered"]["2-Opt"]["mean_len"] - summary["clustered"]["SimAnneal"]["mean_len"]) / summary["clustered"]["2-Opt"]["mean_len"] * 100
    u_rt_ratio = summary["uniform"]["SimAnneal"]["mean_ms"] / max(summary["uniform"]["2-Opt"]["mean_ms"], 1e-6)
    c_rt_ratio = summary["clustered"]["SimAnneal"]["mean_ms"] / max(summary["clustered"]["2-Opt"]["mean_ms"], 1e-6)

    h1_pass = (u_2o_imp >= 8.0 and c_2o_imp >= 8.0)
    h2_pass = (u_sa_vs_2o >= 2.0 and c_sa_vs_2o >= 2.0 and u_rt_ratio <= 10.0 and c_rt_ratio <= 10.0)

    if h1_pass and h2_pass:
        verdict_zh, verdict_en = "成立", "Supported"
    elif h1_pass or h2_pass:
        verdict_zh, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict_zh, verdict_en = "已否证", "Refuted"

    payload = {
        "experiment": "TSP Nearest Neighbor vs 2-Opt vs Simulated Annealing (N=40, 12 seeds)",
        "seeds": SEEDS,
        "hypothesis": "H1: 2-Opt reduces NN tour length by >=8% on both uniform & clustered N=40. H2: 4500-step Simulated Annealing beats 2-Opt by >=2% on both regimes while staying within 10x of 2-Opt runtime.",
        "failure_criteria": "If either H1 or H2 (including the 10x runtime bound) fails across 12 seeds, downgrade from Supported to Partially Supported or Refuted.",
        "metrics": {
            "uniform_2opt_improvement_pct": round(u_2o_imp, 2),
            "clustered_2opt_improvement_pct": round(c_2o_imp, 2),
            "uniform_sa_vs_2opt_pct": round(u_sa_vs_2o, 2),
            "clustered_sa_vs_2opt_pct": round(c_sa_vs_2o, 2),
            "uniform_sa_runtime_ratio_vs_2opt": round(u_rt_ratio, 2),
            "clustered_sa_runtime_ratio_vs_2opt": round(c_rt_ratio, 2),
        },
        "summary": summary,
        "official_verdict": verdict_zh,
        "verdict_en": verdict_en,
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    algos = ["NN", "2-Opt", "SimAnneal"]
    colors = ["#64748b", "#0ea5e9", "#f59e0b"]
    x = [0, 1]; w = 0.25
    for idx, alg in enumerate(algos):
        means = [summary[m][alg]["mean_len"] for m in modes]
        stds = [summary[m][alg]["std_len"] for m in modes]
        axes[0].bar([xi + (idx-1)*w for xi in x], means, width=w, yerr=stds, capsize=4, label=alg, color=colors[idx])
    axes[0].set_xticks(x); axes[0].set_xticklabels(["Uniform (N=40)", "4-Cluster (N=40)"])
    axes[0].set_ylabel("Mean Tour Length (+/- 1 SD)")
    axes[0].set_title("Tour Quality Across 12 Seeds")
    axes[0].legend(); axes[0].grid(axis="y", alpha=0.3)

    for idx, alg in enumerate(algos):
        means = [summary[m][alg]["mean_ms"] for m in modes]
        stds = [summary[m][alg]["std_ms"] for m in modes]
        axes[1].bar([xi + (idx-1)*w for xi in x], means, width=w, yerr=stds, capsize=4, label=alg, color=colors[idx])
    axes[1].set_xticks(x); axes[1].set_xticklabels(["Uniform (N=40)", "4-Cluster (N=40)"])
    axes[1].set_ylabel("Runtime (ms, +/- 1 SD)")
    axes[1].set_title("Wall-Clock Runtime Across 12 Seeds")
    axes[1].legend(loc="upper left"); axes[1].grid(axis="y", alpha=0.3)

    fig.suptitle(f"Euclidean TSP (N=40, 12 Seeds): NN vs 2-Opt vs SA — Verdict: {verdict_en}", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print(f"[DONE] P11 V3 verdict={verdict_zh} ({verdict_en}) | 2-Opt imp: U={u_2o_imp:.2f}%, C={c_2o_imp:.2f}% | SA vs 2-Opt: U={u_sa_vs_2o:.2f}%, C={c_sa_vs_2o:.2f}% | RT ratio: U={u_rt_ratio:.1f}x, C={c_rt_ratio:.1f}x")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        self_test(); run_experiment()
