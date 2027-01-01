"""Benchmark P01 (V2): 5-instance true quartiles (p25, median, p75), deduplicated edges, asymmetric log error bars."""
import csv, json, pathlib, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from apsp_algos import floyd_warshall, johnson_apsp, repeated_dijkstra, repeated_bellman_ford

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DATA_DIR.mkdir(exist_ok=True)
ASSETS_DIR.mkdir(exist_ok=True)


def gen_graph(n: int, regime: str, seed: int):
    rng = random.Random(seed)
    edge_map = [{} for _ in range(n)]
    if regime == "sparse_pos":
        for u in range(n):
            edge_map[u][(u + 1) % n] = rng.randint(1, 20)
            while len(edge_map[u]) < min(3, n - 1):
                v = rng.randrange(n)
                if v != u and v not in edge_map[u]:
                    edge_map[u][v] = rng.randint(1, 30)
    elif regime == "dense_pos":
        for u in range(n):
            for v in range(n):
                if u != v and rng.random() < 0.30:
                    edge_map[u][v] = rng.randint(1, 50)
    elif regime == "sparse_neg":
        pot = [rng.randint(-15, 15) for _ in range(n)]
        for u in range(n):
            v = (u + 1) % n
            edge_map[u][v] = rng.randint(1, 15) + pot[v] - pot[u]
            while len(edge_map[u]) < min(3, n - 1):
                v2 = rng.randrange(n)
                if v2 != u and v2 not in edge_map[u]:
                    edge_map[u][v2] = rng.randint(1, 15) + pot[v2] - pot[u]
    return [[(v, w) for v, w in m.items()] for m in edge_map]


def time_instance(fn, n, adj, repeats=3):
    fn(n, adj)  # 1 warmup
    ts = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn(n, adj)
        ts.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(ts)


def main():
    ns = [20, 40, 65, 90, 120]
    regimes = [
        ("sparse_pos", "Sparse Non-Negative (E = 3V)"),
        ("dense_pos", "Medium-Dense Non-Negative (p = 0.30)"),
        ("sparse_neg", "Sparse Negative-Edge (No Neg Cycle)"),
    ]
    rows = []
    for regime, _ in regimes:
        algos = [
            ("Floyd-Warshall", floyd_warshall),
            ("Johnson", johnson_apsp),
        ]
        if regime != "sparse_neg":
            algos.append(("Repeated Dijkstra", repeated_dijkstra))
        algos.append(("Repeated Bellman-Ford (<=65)", repeated_bellman_ford))

        for n in ns:
            graphs = [gen_graph(n, regime, 1000 + n * 17 + i) for i in range(5)]
            for name, fn in algos:
                if "Bellman-Ford" in name and n > 65:
                    continue
                samples = sorted(time_instance(fn, n, g, repeats=3) for g in graphs)
                q25, med, q75 = samples[1], samples[2], samples[3]
                rows.append({
                    "regime": regime, "n": n, "algorithm": name,
                    "p25_ms": round(q25, 4), "median_ms": round(med, 4), "p75_ms": round(q75, 4),
                })

    with (DATA_DIR / "benchmark_results.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "algorithm", "p25_ms", "median_ms", "p75_ms"])
        w.writeheader()
        w.writerows(rows)
    (DATA_DIR / "benchmark_summary.json").write_text(
        json.dumps({"rows": rows}, indent=2) + "\n", encoding="utf-8"
    )

    styles = {
        "Floyd-Warshall": ("#2563eb", "o"),
        "Johnson": ("#059669", "D"),
        "Repeated Dijkstra": ("#d97706", "^"),
        "Repeated Bellman-Ford (<=65)": ("#dc2626", "x"),
    }
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.1), sharey=True)
    handles_map = {}
    for ax, (regime, title) in zip(axes, regimes):
        sub = [r for r in rows if r["regime"] == regime]
        for algo, (col, mk) in styles.items():
            pts = [r for r in sub if r["algorithm"] == algo]
            if not pts:
                continue
            xs = [r["n"] for r in pts]
            meds = [r["median_ms"] for r in pts]
            lo = [max(0.0, r["median_ms"] - r["p25_ms"]) for r in pts]
            hi = [max(0.0, r["p75_ms"] - r["median_ms"]) for r in pts]
            eb = ax.errorbar(xs, meds, yerr=[lo, hi], label=algo, color=col, marker=mk,
                             linewidth=2.0, markersize=6, capsize=3)
            handles_map[algo] = eb
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Vertices |V|", fontsize=10)
        ax.set_yscale("log")
        ax.set_xticks(ns)
        ax.grid(True, which="both", linestyle="--", alpha=0.35)
    axes[2].text(0.97, 0.05, "Dijkstra omitted (negative weights)", transform=axes[2].transAxes,
                 ha="right", va="bottom", fontsize=8.5, style="italic", color="#475569",
                 bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#cbd5e1", alpha=0.9))
    axes[0].set_ylabel("CPU Median Time (ms, log scale, IQR [p25, p75])", fontsize=10)
    fig.suptitle("All-Pairs Shortest Paths Scaling (V2): 5-Instance Median & True IQR",
                 fontsize=13, fontweight="bold", y=0.98)
    fig.legend(list(handles_map.values()), list(handles_map.keys()),
               loc="upper center", bbox_to_anchor=(0.5, 0.925), ncol=4, fontsize=9, frameon=True)
    fig.tight_layout(rect=[0, 0, 1, 0.87])
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)
    print(f"P01 V2 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    main()
