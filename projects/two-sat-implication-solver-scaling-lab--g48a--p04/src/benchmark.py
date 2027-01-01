"""Benchmark P04 (V2): 5-instance true quartiles, shuffled hidden UNSAT gadgets, capped DPLL, asymmetric log bars."""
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
        for _ in range(n):
            u, v = rng.sample(range(1, n + 1), 2)
            clauses.append((u if rng.random() < 0.5 else -u, v if rng.random() < 0.5 else -v))
    else:
        # Shuffled hidden contradiction on random high-index variables (avoids trivial (1,2) DPLL bias)
        for _ in range(int(1.6 * n)):
            u, v = rng.sample(range(1, n + 1), 2)
            lu = u if planted[u - 1] else -u
            lv = v if rng.random() < 0.5 else -v
            clauses.append((lu, lv))
        a, b = rng.sample(range(max(1, n // 2), n + 1), 2)
        clauses.extend([(a, b), (-a, b), (a, -b), (-a, -b)])
        rng.shuffle(clauses)
    return clauses


def time_inst(fn, n, cl, repeats=3):
    fn(n, cl)
    ts = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn(n, cl)
        ts.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(ts)


def main():
    ns = [50, 150, 350, 700, 1200]
    regimes = [
        ("planted_sat", "Planted SAT (m = 1.8n)"),
        ("critical_threshold", "Critical Threshold (m = 1.0n)"),
        ("unsat_contradiction", "Hidden UNSAT Contradiction (m ≈ 1.6n)"),
    ]
    rows = []
    for regime, _ in regimes:
        algos = [
            ("Tarjan SCC", solve_tarjan_scc),
            ("Kosaraju SCC", solve_kosaraju_scc),
            ("DPLL Unit-Prop (<=150)", lambda n, c: solve_dpll(n, c, max_branches=5000)),
        ]
        if regime == "planted_sat":
            algos.append(("Papadimitriou (<=350)", lambda n, c: solve_papadimitriou(n, c, max_steps=min(4000, 2 * n * n))))

        for n in ns:
            instances = [gen_2sat(n, regime, 4000 + n * 11 + i) for i in range(5)]
            for name, fn in algos:
                if "Papadimitriou" in name and n > 350:
                    continue
                if "DPLL" in name and n > 150:
                    continue
                samples = sorted(time_inst(fn, n, cl, repeats=3) for cl in instances)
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
        "Tarjan SCC": ("#2563eb", "o"),
        "Kosaraju SCC": ("#059669", "D"),
        "DPLL Unit-Prop (<=150)": ("#d97706", "^"),
        "Papadimitriou (<=350)": ("#dc2626", "x"),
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
        ax.set_xlabel("Variables n", fontsize=10)
        ax.set_yscale("log")
        ax.set_xticks(ns)
        ax.grid(True, which="both", linestyle="--", alpha=0.35)
    axes[0].set_ylabel("CPU Median Time (ms, log scale, IQR [p25, p75])", fontsize=10)
    fig.suptitle("2-SAT Solver Scaling (V2): 5-Instance Median, Shuffled Hidden UNSAT & True IQR",
                 fontsize=13, fontweight="bold", y=0.98)
    fig.legend(list(handles_map.values()), list(handles_map.keys()),
               loc="upper center", bbox_to_anchor=(0.5, 0.925), ncol=4, fontsize=9, frameon=True)
    fig.tight_layout(rect=[0, 0, 1, 0.87])
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)
    print(f"P04 V2 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    main()
