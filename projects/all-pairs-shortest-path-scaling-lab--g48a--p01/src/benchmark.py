"""Benchmark P01: All-Pairs Shortest Paths across Sparse, Medium-Dense, and Negative-Edge Sparse regimes."""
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
    adj = [[] for _ in range(n)]
    if regime == "sparse_pos":
        for u in range(n):
            adj[u].append(((u + 1) % n, rng.randint(1, 20)))
            for _ in range(2):
                v = rng.randrange(n)
                if v != u:
                    adj[u].append((v, rng.randint(1, 30)))
    elif regime == "dense_pos":
        for u in range(n):
            for v in range(n):
                if u != v and rng.random() < 0.30:
                    adj[u].append((v, rng.randint(1, 50)))
    elif regime == "sparse_neg":
        # Potential-shifted negative edges guaranteed free of negative cycles
        pot = [rng.randint(-15, 15) for _ in range(n)]
        for u in range(n):
            v = (u + 1) % n
            w = max(1, rng.randint(1, 15)) + pot[v] - pot[u]
            adj[u].append((v, w))
            for _ in range(2):
                v2 = rng.randrange(n)
                if v2 != u:
                    w2 = rng.randint(1, 15) + pot[v2] - pot[u]
                    adj[u].append((v2, w2))
    return adj


def time_fn(fn, n, adj, repeats=3):
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn(n, adj)
        times.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(times)


def main():
    ns = [20, 40, 65, 90, 120]
    regimes = [
        ("sparse_pos", "Sparse Non-Negative (E ≈ 3V)"),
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
            graphs = [gen_graph(n, regime, 1000 + n * 17 + i) for i in range(3)]
            for name, fn in algos:
                if "Bellman-Ford" in name and n > 65:
                    continue
                samples = [time_fn(fn, n, g, repeats=2 if n >= 90 else 3) for g in graphs]
                samples.sort()
                med = statistics.median(samples)
                iqr = samples[-1] - samples[0]
                rows.append({
                    "regime": regime,
                    "n": n,
                    "algorithm": name,
                    "median_ms": round(med, 4),
                    "iqr_ms": round(iqr, 4),
                })

    csv_path = DATA_DIR / "benchmark_results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "algorithm", "median_ms", "iqr_ms"])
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
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), sharey=True)
    for ax, (regime, title) in zip(axes, regimes):
        sub = [r for r in rows if r["regime"] == regime]
        for algo, (col, mk) in styles.items():
            pts = [r for r in sub if r["algorithm"] == algo]
            if not pts:
                continue
            xs = [r["n"] for r in pts]
            ys = [r["median_ms"] for r in pts]
            errs = [r["iqr_ms"] / 2.0 for r in pts]
            ax.errorbar(xs, ys, yerr=errs, label=algo, color=col, marker=mk,
                        linewidth=2.0, markersize=6, capsize=3)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Vertices |V|", fontsize=10)
        ax.set_yscale("log")
        ax.set_xticks(ns)
        ax.grid(True, which="both", linestyle="--", alpha=0.35)
    axes[0].set_ylabel("CPU Median Time (ms, log scale, ±IQR/2)", fontsize=10)
    axes[0].legend(loc="upper left", fontsize=8.5, framealpha=0.92)
    axes[2].legend(loc="lower right", fontsize=8.5, framealpha=0.92)
    fig.suptitle("All-Pairs Shortest Paths Scaling (V1): Floyd-Warshall vs Johnson vs Dijkstra vs Bellman-Ford",
                 fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)
    print(f"P01 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    main()
