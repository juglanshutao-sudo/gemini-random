"""Benchmark P02 (V2): 5-instance true quartiles, warmup+3 repeats, asymmetric log error bars, actual_v/e logging."""
import csv, json, pathlib, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from maxflow_algos import edmonds_karp, dinic, push_relabel_fifo, capacity_scaling

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DATA_DIR.mkdir(exist_ok=True)
ASSETS_DIR.mkdir(exist_ok=True)


def gen_network(n: int, regime: str, seed: int):
    rng = random.Random(seed)
    edges = []
    if regime == "layered_dag":
        layers = 5
        per = max(2, (n - 2) // layers)
        total = 2 + layers * per
        s, t = 0, total - 1
        for i in range(per):
            edges.append((s, 1 + i, rng.randint(10, 100)))
            edges.append((1 + (layers - 1) * per + i, t, rng.randint(10, 100)))
        for L in range(layers - 1):
            for i in range(per):
                u = 1 + L * per + i
                for _ in range(3):
                    v = 1 + (L + 1) * per + rng.randrange(per)
                    edges.append((u, v, rng.randint(5, 80)))
        return total, edges, s, t
    elif regime == "sparse_random":
        s, t = 0, n - 1
        for u in range(n - 1):
            edges.append((u, u + 1, rng.randint(10, 100)))
            for _ in range(3):
                v = rng.randint(1, n - 1)
                if v != u:
                    edges.append((u, v, rng.randint(1, 200)))
        return n, edges, s, t
    else:
        s, t = 0, n - 1
        for u in range(n - 1):
            edges.append((u, u + 1, rng.randint(1000, 100000)))
            for _ in range(4):
                v = rng.randint(1, n - 1)
                if v != u:
                    cap = rng.choice([1, 2, 5, rng.randint(5000, 50000)])
                    edges.append((u, v, cap))
        return n, edges, s, t


def time_inst(fn, tot, edges, s, t, repeats=3):
    fn(tot, edges, s, t)
    ts = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn(tot, edges, s, t)
        ts.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(ts)


def main():
    ns = [30, 60, 100, 160, 220]
    regimes = [
        ("layered_dag", "Layered Flow DAG (5 Layers)"),
        ("sparse_random", "Sparse Random Network (E ≈ 4V)"),
        ("high_cap_mixed", "Mixed-Scale High-Capacity Network"),
    ]
    algos = [
        ("Edmonds-Karp", edmonds_karp),
        ("Dinic (Iter)", dinic),
        ("Push-Relabel (FIFO, no gap)", push_relabel_fifo),
        ("Capacity Scaling", capacity_scaling),
    ]
    rows = []
    for regime, _ in regimes:
        for n in ns:
            instances = [gen_network(n, regime, 2000 + n * 13 + i) for i in range(5)]
            act_v = instances[0][0]
            act_e = len(instances[0][1])
            for name, fn in algos:
                samples = sorted(time_inst(fn, tot, edges, s, t, repeats=2 if n >= 160 else 3)
                                 for tot, edges, s, t in instances)
                q25, med, q75 = samples[1], samples[2], samples[3]
                rows.append({
                    "regime": regime, "n": n, "actual_v": act_v, "actual_e": act_e, "algorithm": name,
                    "p25_ms": round(q25, 4), "median_ms": round(med, 4), "p75_ms": round(q75, 4),
                })

    with (DATA_DIR / "benchmark_results.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "actual_v", "actual_e", "algorithm", "p25_ms", "median_ms", "p75_ms"])
        w.writeheader()
        w.writerows(rows)
    (DATA_DIR / "benchmark_summary.json").write_text(
        json.dumps({"rows": rows}, indent=2) + "\n", encoding="utf-8"
    )

    styles = {
        "Edmonds-Karp": ("#dc2626", "x"),
        "Dinic (Iter)": ("#059669", "D"),
        "Push-Relabel (FIFO, no gap)": ("#7c3aed", "s"),
        "Capacity Scaling": ("#2563eb", "o"),
    }
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.1), sharey=True)
    handles_map = {}
    for ax, (regime, title) in zip(axes, regimes):
        sub = [r for r in rows if r["regime"] == regime]
        for algo, (col, mk) in styles.items():
            pts = [r for r in sub if r["algorithm"] == algo]
            xs = [r["n"] for r in pts]
            meds = [r["median_ms"] for r in pts]
            lo = [max(0.0, r["median_ms"] - r["p25_ms"]) for r in pts]
            hi = [max(0.0, r["p75_ms"] - r["median_ms"]) for r in pts]
            eb = ax.errorbar(xs, meds, yerr=[lo, hi], label=algo, color=col, marker=mk,
                             linewidth=2.0, markersize=6, capsize=3)
            handles_map[algo] = eb
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Target Vertices |V|", fontsize=10)
        ax.set_yscale("log")
        ax.set_xticks(ns)
        ax.grid(True, which="both", linestyle="--", alpha=0.35)
    axes[0].set_ylabel("CPU Median Time (ms, log scale, IQR [p25, p75])", fontsize=10)
    fig.suptitle("Maximum Flow Scaling (V2): 5-Instance Median & True IQR",
                 fontsize=13, fontweight="bold", y=0.98)
    fig.legend(list(handles_map.values()), list(handles_map.keys()),
               loc="upper center", bbox_to_anchor=(0.5, 0.925), ncol=4, fontsize=9, frameon=True)
    fig.tight_layout(rect=[0, 0, 1, 0.87])
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)
    print(f"P02 V2 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    main()
