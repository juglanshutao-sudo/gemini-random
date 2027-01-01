"""Benchmark P04: 2-SAT Solvers across Planted-SAT, Near-Threshold, and UNSAT Contradiction regimes."""
import csv, json, pathlib, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from twosat_algos import solve_tarjan_scc, solve_kosaraju_scc, solve_papadimitriou, solve_dpll

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DATA_DIR.mkdir(exist_ok=True)
ASSETS_DIR.mkdir(exist_ok=True)


def gen_2sat(n: int, regime: str, seed: int):
    rng = random.Random(seed)
    planted = [rng.choice([False, True]) for _ in range(n)]
    clauses = []
    if regime == "planted_sat":
        for _ in range(int(1.8 * n)):
            u, v = rng.sample(range(1, n + 1), 2)
            lu = u if planted[u - 1] else -u
            lv = v if rng.random() < 0.5 else -v
            clauses.append((lu, lv) if rng.random() < 0.5 else (lv, lu))
    elif regime == "critical_threshold":
        # Random 2-SAT at m = 1.0 * n (exact phase transition threshold)
        for _ in range(n):
            u, v = rng.sample(range(1, n + 1), 2)
            clauses.append((u if rng.random() < 0.5 else -u, v if rng.random() < 0.5 else -v))
    else:
        # Guaranteed UNSAT: planted clauses + hidden contradiction ring
        for _ in range(int(1.6 * n)):
            u, v = rng.sample(range(1, n + 1), 2)
            lu = u if planted[u - 1] else -u
            lv = v if rng.random() < 0.5 else -v
            clauses.append((lu, lv))
        clauses.extend([(1, 2), (-1, 2), (1, -2), (-1, -2)])
    return clauses


def main():
    ns = [50, 150, 350, 700, 1200]
    regimes = [
        ("planted_sat", "Planted SAT (m = 1.8n)"),
        ("critical_threshold", "Critical Phase Threshold (m = 1.0n)"),
        ("unsat_contradiction", "UNSAT Contradiction (m ≈ 1.6n)"),
    ]
    rows = []
    for regime, _ in regimes:
        algos = [
            ("Tarjan SCC", solve_tarjan_scc),
            ("Kosaraju SCC", solve_kosaraju_scc),
            ("DPLL Unit-Prop (<=150)", solve_dpll),
        ]
        if regime == "planted_sat":
            algos.append(("Papadimitriou Walk (<=350)", lambda n, c: solve_papadimitriou(n, c, max_steps=min(4000, 2 * n * n))))

        for n in ns:
            instances = [gen_2sat(n, regime, 4000 + n * 11 + i) for i in range(3)]
            for name, fn in algos:
                if "Papadimitriou" in name and n > 350:
                    continue
                if "DPLL" in name and n > 150:
                    continue
                samples = []
                for cl in instances:
                    t0 = time.perf_counter()
                    fn(n, cl)
                    samples.append((time.perf_counter() - t0) * 1000.0)
                samples.sort()
                rows.append({
                    "regime": regime,
                    "n": n,
                    "algorithm": name,
                    "median_ms": round(statistics.median(samples), 4),
                    "iqr_ms": round(samples[-1] - samples[0], 4),
                })

    with (DATA_DIR / "benchmark_results.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "algorithm", "median_ms", "iqr_ms"])
        w.writeheader()
        w.writerows(rows)
    (DATA_DIR / "benchmark_summary.json").write_text(
        json.dumps({"rows": rows}, indent=2) + "\n", encoding="utf-8"
    )

    styles = {
        "Tarjan SCC": ("#2563eb", "o"),
        "Kosaraju SCC": ("#059669", "D"),
        "DPLL Unit-Prop (<=150)": ("#d97706", "^"),
        "Papadimitriou Walk (<=350)": ("#dc2626", "x"),
    }
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), sharey=True)
    for ax, (regime, title) in zip(axes, regimes):
        sub = [r for r in rows if r["regime"] == regime]
        for algo, (col, mk) in styles.items():
            pts = [r for r in sub if r["algorithm"] == algo]
            if not pts:
                continue
            ax.errorbar([r["n"] for r in pts], [r["median_ms"] for r in pts],
                        yerr=[r["iqr_ms"] / 2.0 for r in pts], label=algo,
                        color=col, marker=mk, linewidth=2.0, markersize=6, capsize=3)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Variables n", fontsize=10)
        ax.set_yscale("log")
        ax.set_xticks(ns)
        ax.grid(True, which="both", linestyle="--", alpha=0.35)
    axes[0].set_ylabel("CPU Median Time (ms, log scale, ±IQR/2)", fontsize=10)
    axes[0].legend(loc="upper left", fontsize=8.5, framealpha=0.92)
    axes[2].legend(loc="lower right", fontsize=8.5, framealpha=0.92)
    fig.suptitle("2-SAT Solver Scaling (V1): Tarjan SCC vs Kosaraju SCC vs DPLL vs Papadimitriou",
                 fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)
    print(f"P04 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    main()
