"""Benchmark P03: Graph Coloring runtime & chromatic quality across ER, Crown/Bipartite, and Clustered graphs."""
import csv, json, pathlib, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from coloring_algos import greedy_sequential, welsh_powell, dsatur_heuristic, dsatur_exact_bnb

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DATA_DIR.mkdir(exist_ok=True)
ASSETS_DIR.mkdir(exist_ok=True)


def gen_graph(n: int, regime: str, seed: int):
    rng = random.Random(seed)
    adj = [set() for _ in range(n)]
    if regime == "er_sparse":
        p = min(0.35, 6.0 / max(n, 1))
        for u in range(n):
            for v in range(u + 1, n):
                if rng.random() < p:
                    adj[u].add(v)
                    adj[v].add(u)
    elif regime == "clustered_k4":
        # 4-colorable dense-ish multipartite graph
        parts = [i % 4 for i in range(n)]
        rng.shuffle(parts)
        for u in range(n):
            for v in range(u + 1, n):
                if parts[u] != parts[v] and rng.random() < 0.35:
                    adj[u].add(v)
                    adj[v].add(u)
    else:
        # Crown-like adversarial bipartite (chi=2) with interleaved ordering
        half = n // 2
        for i in range(half):
            for j in range(half):
                if i != j and rng.random() < 0.55:
                    u, v = 2 * i, 2 * j + 1
                    adj[u].add(v)
                    adj[v].add(u)
    return adj


def main():
    ns = [16, 24, 36, 56, 84]
    regimes = [
        ("er_sparse", "Sparse ER Random (E ≈ 3V)"),
        ("clustered_k4", "4-Partite Clustered (χ ≤ 4)"),
        ("adversarial_bipartite", "Interleaved Bipartite (χ = 2)"),
    ]
    algos = [
        ("Greedy Sequential", greedy_sequential),
        ("Welsh-Powell", welsh_powell),
        ("DSATUR Heuristic", dsatur_heuristic),
        ("Exact DSATUR B&B (<=36)", dsatur_exact_bnb),
    ]
    rows = []
    for regime, _ in regimes:
        for n in ns:
            graphs = [gen_graph(n, regime, 3000 + n * 19 + i) for i in range(3)]
            for name, fn in algos:
                if "Exact" in name and n > 36:
                    continue
                times, ks = [], []
                for g in graphs:
                    t0 = time.perf_counter()
                    k, _ = fn(g)
                    times.append((time.perf_counter() - t0) * 1000.0)
                    ks.append(k)
                times.sort()
                rows.append({
                    "regime": regime,
                    "n": n,
                    "algorithm": name,
                    "colors_mean": round(statistics.mean(ks), 2),
                    "median_ms": round(statistics.median(times), 4),
                    "iqr_ms": round(times[-1] - times[0], 4),
                })

    with (DATA_DIR / "benchmark_results.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "algorithm", "colors_mean", "median_ms", "iqr_ms"])
        w.writeheader()
        w.writerows(rows)
    (DATA_DIR / "benchmark_summary.json").write_text(
        json.dumps({"rows": rows}, indent=2) + "\n", encoding="utf-8"
    )

    styles = {
        "Greedy Sequential": ("#d97706", "^"),
        "Welsh-Powell": ("#2563eb", "o"),
        "DSATUR Heuristic": ("#059669", "D"),
        "Exact DSATUR B&B (<=36)": ("#dc2626", "x"),
    }
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 7.6), sharex=True)
    for col_idx, (regime, title) in enumerate(regimes):
        sub = [r for r in rows if r["regime"] == regime]
        ax_t = axes[0][col_idx]
        ax_k = axes[1][col_idx]
        for algo, (col, mk) in styles.items():
            pts = [r for r in sub if r["algorithm"] == algo]
            if not pts:
                continue
            xs = [r["n"] for r in pts]
            ax_t.errorbar(xs, [r["median_ms"] for r in pts], yerr=[r["iqr_ms"] / 2.0 for r in pts],
                          label=algo, color=col, marker=mk, linewidth=2.0, markersize=6, capsize=3)
            ax_k.plot(xs, [r["colors_mean"] for r in pts], label=algo, color=col, marker=mk,
                      linewidth=2.0, markersize=6)
        ax_t.set_title(title, fontsize=11, fontweight="bold")
        ax_t.set_yscale("log")
        ax_t.grid(True, which="both", linestyle="--", alpha=0.35)
        ax_k.set_xlabel("Vertices |V|", fontsize=10)
        ax_k.set_xticks(ns)
        ax_k.grid(True, which="both", linestyle="--", alpha=0.35)
    axes[0][0].set_ylabel("CPU Median Time (ms, log, ±IQR/2)", fontsize=10)
    axes[1][0].set_ylabel("Mean Colors Used (lower is better)", fontsize=10)
    axes[0][2].legend(loc="lower right", fontsize=8.5, framealpha=0.92)
    fig.suptitle("Graph Coloring Scaling & Quality (V1): Greedy vs Welsh-Powell vs DSATUR vs Exact B&B",
                 fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)
    print(f"P03 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    main()
