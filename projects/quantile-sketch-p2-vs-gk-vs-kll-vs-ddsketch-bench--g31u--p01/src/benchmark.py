import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sketches import P2Quantile, GKSketch, KLLSketch, DDSketch


def generate_stream(regime: str, n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if regime == "uniform_iid":
        return rng.uniform(1.0, 1000.0, size=n)
    if regime == "pareto_heavy_tail":
        return 1.0 + rng.pareto(1.5, size=n) * 10.0
    if regime == "bimodal_mixture":
        half = n // 2
        a = rng.normal(15.0, 2.0, size=half)
        b = rng.normal(500.0, 25.0, size=n - half)
        x = np.concatenate([a, b])
        rng.shuffle(x)
        return np.clip(x, 0.5, None)
    if regime == "adversarial_sorted":
        x = 1.0 + rng.exponential(50.0, size=n)
        x.sort()
        return x
    raise ValueError(regime)


def exact_rank_error(sorted_data: np.ndarray, q: float, est: float) -> float:
    rank = np.searchsorted(sorted_data, est, side="left") / len(sorted_data)
    return abs(rank - q)


def run_benchmark():
    n = 15000
    n_seeds = 8
    qs = [0.50, 0.90, 0.99]
    regimes = ["uniform_iid", "pareto_heavy_tail", "bimodal_mixture", "adversarial_sorted"]
    summary = {"n": n, "n_seeds": n_seeds, "quantiles": qs, "regimes": {}, "budget_sweep": {}}

    for regime in regimes:
        per_m = {m: {"rank_err_99": [], "rel_err_99": [], "max_rank_err": [], "mem": [], "time_ms": []}
                 for m in ["P2", "GK (eps=0.01)", "KLL (k=128)", "DDSketch (a=0.01)"]}
        for s in range(n_seeds):
            data = generate_stream(regime, n, 100 + s)
            sdata = np.sort(data)
            true_qs = {q: float(np.quantile(sdata, q)) for q in qs}

            # P2 (one instance per quantile)
            t0 = time.perf_counter()
            p2s = {q: P2Quantile(q) for q in qs}
            for v in data:
                for obj in p2s.values():
                    obj.add(v)
            t1 = time.perf_counter()
            ests = {q: p2s[q].quantile() for q in qs}
            per_m["P2"]["rank_err_99"].append(exact_rank_error(sdata, 0.99, ests[0.99]))
            per_m["P2"]["rel_err_99"].append(abs(ests[0.99] - true_qs[0.99]) / max(1e-12, abs(true_qs[0.99])))
            per_m["P2"]["max_rank_err"].append(max(exact_rank_error(sdata, q, ests[q]) for q in qs))
            per_m["P2"]["mem"].append(sum(o.memory_units() for o in p2s.values()))
            per_m["P2"]["time_ms"].append((t1 - t0) * 1000.0)

            for label, ctor in [
                ("GK (eps=0.01)", lambda: GKSketch(eps=0.01)),
                ("KLL (k=128)", lambda: KLLSketch(k=128, seed=s)),
                ("DDSketch (a=0.01)", lambda: DDSketch(alpha=0.01)),
            ]:
                t0 = time.perf_counter()
                sk = ctor()
                for v in data:
                    sk.add(v)
                t1 = time.perf_counter()
                ests = {q: sk.quantile(q) for q in qs}
                per_m[label]["rank_err_99"].append(exact_rank_error(sdata, 0.99, ests[0.99]))
                per_m[label]["rel_err_99"].append(abs(ests[0.99] - true_qs[0.99]) / max(1e-12, abs(true_qs[0.99])))
                per_m[label]["max_rank_err"].append(max(exact_rank_error(sdata, q, ests[q]) for q in qs))
                per_m[label]["mem"].append(sk.memory_units())
                per_m[label]["time_ms"].append((t1 - t0) * 1000.0)

        summary["regimes"][regime] = {}
        for m, d in per_m.items():
            summary["regimes"][regime][m] = {
                "rank_err_99_mean": float(np.mean(d["rank_err_99"])),
                "rank_err_99_std": float(np.std(d["rank_err_99"])),
                "rel_err_99_mean": float(np.mean(d["rel_err_99"])),
                "rel_err_99_std": float(np.std(d["rel_err_99"])),
                "max_rank_err_mean": float(np.mean(d["max_rank_err"])),
                "max_rank_err_std": float(np.std(d["max_rank_err"])),
                "mem_mean": float(np.mean(d["mem"])),
                "time_ms_mean": float(np.mean(d["time_ms"])),
            }

    # Budget sweep on Pareto heavy tail (p99 relative value error vs memory units)
    sweep_data = [generate_stream("pareto_heavy_tail", n, 500 + s) for s in range(6)]
    sweep_sorted = [np.sort(d) for d in sweep_data]
    sweep_true99 = [float(np.quantile(sd, 0.99)) for sd in sweep_sorted]

    for name, params, maker in [
        ("GK", [0.05, 0.02, 0.01, 0.005], lambda p, s: GKSketch(eps=p)),
        ("KLL", [32, 64, 128, 256], lambda p, s: KLLSketch(k=p, seed=s)),
        ("DDSketch", [0.05, 0.02, 0.01, 0.005], lambda p, s: DDSketch(alpha=p)),
    ]:
        pts = []
        for p in params:
            mems, rels, rerrs = [], [], []
            for s, data in enumerate(sweep_data):
                sk = maker(p, s)
                for v in data:
                    sk.add(v)
                est = sk.quantile(0.99)
                mems.append(sk.memory_units())
                rels.append(abs(est - sweep_true99[s]) / sweep_true99[s])
                rerrs.append(exact_rank_error(sweep_sorted[s], 0.99, est))
            pts.append({"param": p, "mem_mean": float(np.mean(mems)),
                        "rel_err_99_mean": float(np.mean(rels)),
                        "rank_err_99_mean": float(np.mean(rerrs))})
        summary["budget_sweep"][name] = pts

    out_dir = Path(__file__).resolve().parent.parent
    (out_dir / "results").mkdir(exist_ok=True)
    (out_dir / "assets").mkdir(exist_ok=True)
    (out_dir / "results" / "benchmark_summary.json").write_text(json.dumps(summary, indent=2))

    # Plot 4-panel benchmark chart
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=150)
    fig.suptitle("Streaming Quantile Sketches Benchmark: P² vs GK vs KLL vs DDSketch", fontsize=13.5, fontweight="bold")
    colors = {"P2": "#64748b", "GK (eps=0.01)": "#0284c7", "KLL (k=128)": "#059669", "DDSketch (a=0.01)": "#d97706"}
    methods = list(colors.keys())
    rlabels = ["Uniform\ni.i.d.", "Pareto\nHeavy Tail", "Bimodal\nMixture", "Adversarial\nSorted"]
    x = np.arange(len(regimes))
    w = 0.19

    # Panel A: Max Rank Error across 4 regimes
    ax = axes[0, 0]
    for i, m in enumerate(methods):
        means = [summary["regimes"][r][m]["max_rank_err_mean"] for r in regimes]
        stds = [summary["regimes"][r][m]["max_rank_err_std"] for r in regimes]
        ax.bar(x + (i - 1.5) * w, means, w, yerr=stds, capsize=3, label=m, color=colors[m], alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels, fontsize=9)
    ax.set_yscale("log")
    ax.set_ylabel("Max Rank Error across q={0.5, 0.9, 0.99} (log)")
    ax.set_title("A. Rank Error Across 4 Stream Regimes (n=15k, 8 seeds)")
    ax.legend(fontsize=8, ncol=2, loc="upper left")
    ax.grid(axis="y", alpha=0.25)

    # Panel B: p99 Relative Value Error
    ax = axes[0, 1]
    for i, m in enumerate(methods):
        means = [max(1e-5, summary["regimes"][r][m]["rel_err_99_mean"]) for r in regimes]
        stds = [summary["regimes"][r][m]["rel_err_99_std"] for r in regimes]
        ax.bar(x + (i - 1.5) * w, means, w, yerr=stds, capsize=3, label=m, color=colors[m], alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels, fontsize=9)
    ax.set_yscale("log")
    ax.set_ylabel("p99 Relative Value Error |q̂ - q| / q (log)")
    ax.set_title("B. Tail (p99) Value Accuracy (Lower = Better)")
    ax.legend(fontsize=8, ncol=2, loc="upper left")
    ax.grid(axis="y", alpha=0.25)

    # Panel C: Pareto p99 Relative Error vs Memory Footprint
    ax = axes[1, 0]
    markers = {"GK": "s-", "KLL": "^-", "DDSketch": "D-"}
    c_map = {"GK": "#0284c7", "KLL": "#059669", "DDSketch": "#d97706"}
    for name in ["GK", "KLL", "DDSketch"]:
        pts = summary["budget_sweep"][name]
        ax.plot([p["mem_mean"] for p in pts], [p["rel_err_99_mean"] for p in pts],
                markers[name], color=c_map[name], lw=2, markersize=6, label=name)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Stored Summary Units (tuples / items / buckets, log)")
    ax.set_ylabel("Pareto p99 Relative Value Error (log)")
    ax.set_title("C. Pareto Tail Accuracy vs Memory Footprint")
    ax.legend(fontsize=8.5)
    ax.grid(True, alpha=0.25)

    # Panel D: Ingestion Latency vs Memory (Pareto regime)
    ax = axes[1, 1]
    for m in methods:
        rec = summary["regimes"]["pareto_heavy_tail"][m]
        ax.scatter(rec["mem_mean"], rec["time_ms_mean"], s=110, color=colors[m], label=m, zorder=4)
        ax.annotate(m.split(" ")[0], (rec["mem_mean"], rec["time_ms_mean"]),
                    textcoords="offset points", xytext=(7, 5), fontsize=8.5)
    ax.set_xscale("log")
    ax.set_xlabel("Summary Footprint (units, log)")
    ax.set_ylabel("15k-Item Ingestion Time (ms)")
    ax.set_title("D. Memory vs Ingestion Throughput (Pareto Stream)")
    ax.grid(True, alpha=0.25)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    print("P01 benchmark complete.")


if __name__ == "__main__":
    run_benchmark()
