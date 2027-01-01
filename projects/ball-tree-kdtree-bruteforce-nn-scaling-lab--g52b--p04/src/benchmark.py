import csv, gc, json, pathlib, platform, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.nn_algos import BruteForceNN, KDTreeNN, BallTreeNN

ROOT = pathlib.Path(__file__).resolve().parent.parent


def gen_points(n: int, dim: int, clustered: bool, seed: int):
    rng = random.Random(seed)
    if not clustered:
        pts = [tuple(rng.uniform(0.0, 1.0) for _ in range(dim)) for _ in range(n)]
        qs = [tuple(rng.uniform(0.0, 1.0) for _ in range(dim)) for _ in range(40)]
    else:
        centers = [tuple(rng.uniform(0.0, 10.0) for _ in range(dim)) for _ in range(8)]
        pts = [tuple(c[d] + rng.gauss(0.0, 0.35) for d in range(dim)) for c in (rng.choice(centers) for _ in range(n))]
        qs = [tuple(c[d] + rng.gauss(0.0, 0.35) for d in range(dim)) for c in (rng.choice(centers) for _ in range(40))]
    return pts, qs


def run():
    regimes = [
        ("2d_uniform", "2D Uniform Spatial", lambda n, s: gen_points(n, 2, False, s)),
        ("8d_clustered", "8D Clustered Manifold", lambda n, s: gen_points(n, 8, True, s)),
        ("16d_uniform", "16D High-Dim (Curse of Dim)", lambda n, s: gen_points(n, 16, False, s)),
    ]
    sizes = [200, 600, 1200, 2400]
    algos = [
        ("brute_force", "Brute-Force Linear", BruteForceNN),
        ("kd_tree", "Axis-Aligned KD-Tree", KDTreeNN),
        ("ball_tree", "Metric Ball-Tree", BallTreeNN),
    ]
    rows = []
    gc.disable()
    try:
        for rkey, _, gen in regimes:
            for n in sizes:
                insts = [gen(n, 5204 + n + k) for k in range(3)]
                ref_dists = [[BruteForceNN(pts).query(q)[1] for q in qs] for pts, qs in insts]
                for akey, _, cls in algos:
                    idx0 = cls(insts[0][0])
                    t_w0 = time.perf_counter()
                    for q in insts[0][1]:
                        idx0.query(q)
                    t_single = max(1e-6, time.perf_counter() - t_w0)
                    batch = max(1, min(10, int(0.010 / t_single)))
                    q_times, b_times, eval_ratios = [], [], []
                    for (pts, qs), rds in zip(insts, ref_dists):
                        for _ in range(2):
                            tb0 = time.perf_counter()
                            index = cls(pts)
                            b_times.append((time.perf_counter() - tb0) * 1000.0)
                        for _ in range(3):
                            tq0 = time.perf_counter()
                            for _ in range(batch):
                                tot_eval = 0
                                for q, rd in zip(qs, rds):
                                    _, dist, ev = index.query(q)
                                    assert abs(dist - rd) <= 1e-9, f"NN mismatch in {akey}: {dist} vs {rd}"
                                    tot_eval += ev
                            q_times.append(((time.perf_counter() - tq0) * 1000.0) / batch)
                            eval_ratios.append(tot_eval / (len(qs) * n))
                    qt = statistics.quantiles(q_times, n=4)
                    rows.append({
                        "regime": rkey, "n": n, "algorithm": akey,
                        "query_40_ms": round(statistics.median(q_times), 4),
                        "p25_ms": round(qt[0], 4), "p75_ms": round(qt[2], 4),
                        "build_ms": round(statistics.median(b_times), 4),
                        "eval_frac_med": round(statistics.median(eval_ratios), 4),
                    })
    finally:
        gc.enable()
    with open(ROOT / "data" / "benchmark_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (ROOT / "data" / "benchmark_summary.json").write_text(json.dumps({
        "meta": {"sizes": sizes, "n_inst": 3, "n_rep": 3, "queries_per_batch": 40, "python": platform.python_version()},
        "rows": rows,
    }, indent=2))

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 6.9), sharex=True)
    styles = {
        "brute_force": ("#d62728", "--", "s"),
        "kd_tree": ("#1f77b4", "-", "o"),
        "ball_tree": ("#2ca02c", "-.", "^"),
    }
    for ci, (rkey, rtitle, _) in enumerate(regimes):
        ax_t, ax_e = axes[0, ci], axes[1, ci]
        for akey, alabel, _ in algos:
            sub = [r for r in rows if r["regime"] == rkey and r["algorithm"] == akey]
            xs = [r["n"] for r in sub]
            ym = [r["query_40_ms"] for r in sub]
            y25, y75 = [r["p25_ms"] for r in sub], [r["p75_ms"] for r in sub]
            ye = [r["eval_frac_med"] for r in sub]
            c, ls, mk = styles[akey]
            ax_t.plot(xs, ym, color=c, ls=ls, marker=mk, lw=1.9, label=alabel)
            ax_t.fill_between(xs, y25, y75, color=c, alpha=0.14)
            ax_e.plot(xs, ye, color=c, ls=ls, marker=mk, lw=1.9)
        if rkey == "16d_uniform":
            ax_e.text(1300, 0.86, "All 3 evaluate ~100% of points", fontsize=8.5, color="#334155", ha="center")
        ax_t.set_yscale("log")
        ax_t.set_title(rtitle, fontsize=10.5, fontweight="bold")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_e.grid(True, which="both", alpha=0.25)
        ax_e.set_ylim(0.0, 1.08)
        ax_e.set_xticks(sizes)
        ax_e.set_xlabel("Dataset Size N")
        if ci == 0:
            ax_t.set_ylabel("40-Query Time (ms, median & IQR)")
            ax_e.set_ylabel("Fraction of Points Evaluated")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.94))
    fig.suptitle("Exact Nearest-Neighbor Search (Pure Python): Brute-Force vs KD-Tree vs Ball-Tree (3 inst x 3 rep, batched)", fontsize=12, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(ROOT / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    print(f"P04 V2 NN Search benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
