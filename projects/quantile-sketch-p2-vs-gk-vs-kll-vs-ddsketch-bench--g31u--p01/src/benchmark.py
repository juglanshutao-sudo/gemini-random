import json
import time
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from sketches import DDSketch, GKSketch, KLLSketch, P2Quantile


def generate_stream(regime: str, n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if regime == "uniform":
        return rng.uniform(1.0, 100.0, size=n)
    if regime == "lognormal_skew":
        return rng.lognormal(mean=2.0, sigma=2.0, size=n)
    if regime == "pareto_heavy_tail":
        return (rng.pareto(a=1.25, size=n) + 1.0) * 10.0
    if regime == "bimodal_drift":
        a = rng.normal(10.0, 1.5, size=n // 2)
        b = rng.normal(500.0, 25.0, size=n - n // 2)
        return np.concatenate([a, b])
    raise ValueError(f"unknown regime {regime}")


def exact_rank_error(sorted_data: np.ndarray, est: float, q: float) -> float:
    """V2 fix (R2 #3): interval rank error against [r_lo, r_hi] so ties are not penalized."""
    n = len(sorted_data)
    r_lo = float(np.searchsorted(sorted_data, est, side="left")) / n
    r_hi = float(np.searchsorted(sorted_data, est, side="right")) / n
    if r_lo <= q <= r_hi:
        return 0.0
    return min(abs(q - r_lo), abs(q - r_hi))


def run_benchmark() -> Dict:
    n_stream = 15000
    n_seeds = 8
    regimes = ["uniform", "lognormal_skew", "pareto_heavy_tail", "bimodal_drift"]
    quantiles = [0.50, 0.95, 0.99]

    results: Dict[str, Dict] = {"regimes": {}, "budget_sweep": {}, "meta": {"n_stream": n_stream, "n_seeds": n_seeds}}

    for reg in regimes:
        per_method: Dict[str, List[Dict]] = {
            "P2 (3 inst)": [],
            "GK (eps=0.005)": [],
            "KLL (k=128)": [],
            "DDSketch (a=0.01)": [],
        }
        for s in range(n_seeds):
            data = generate_stream(reg, n_stream, 1000 + s)
            sdata = np.sort(data)
            true_q = {q: float(np.quantile(sdata, q)) for q in quantiles}
            stream_list = data.tolist()

            # P2 (3 independent instances for 3 quantiles)
            t0 = time.perf_counter()
            p2s = {q: P2Quantile(q) for q in quantiles}
            for v in stream_list:
                for obj in p2s.values():
                    obj.add(v)
            t_p2 = (time.perf_counter() - t0) * 1000.0
            tq0 = time.perf_counter()
            est_p2 = {q: p2s[q].quantile() for q in quantiles}
            tq_p2 = (time.perf_counter() - tq0) * 1e6
            per_method["P2 (3 inst)"].append({
                "rank_err_99": exact_rank_error(sdata, est_p2[0.99], 0.99),
                "rel_err_99": abs(est_p2[0.99] - true_q[0.99]) / max(1e-12, abs(true_q[0.99])),
                "rel_err_50": abs(est_p2[0.50] - true_q[0.50]) / max(1e-12, abs(true_q[0.50])),
                "mem_units": sum(o.memory_units() for o in p2s.values()),
                "mem_bytes": sum(o.memory_bytes() for o in p2s.values()),
                "time_ms": t_p2,
                "query_us": tq_p2,
            })

            # GK (eps=0.005 < 1 - 0.99 so p99 is well inside tolerance band)
            for name, obj in [
                ("GK (eps=0.005)", GKSketch(eps=0.005)),
                ("KLL (k=128)", KLLSketch(k=128, seed=s)),
                ("DDSketch (a=0.01)", DDSketch(alpha=0.01)),
            ]:
                t0 = time.perf_counter()
                for v in stream_list:
                    obj.add(v)
                t_ms = (time.perf_counter() - t0) * 1000.0
                tq0 = time.perf_counter()
                est = {q: obj.quantile(q) for q in quantiles}
                tq_us = (time.perf_counter() - tq0) * 1e6
                per_method[name].append({
                    "rank_err_99": exact_rank_error(sdata, est[0.99], 0.99),
                    "rel_err_99": abs(est[0.99] - true_q[0.99]) / max(1e-12, abs(true_q[0.99])),
                    "rel_err_50": abs(est[0.50] - true_q[0.50]) / max(1e-12, abs(true_q[0.50])),
                    "mem_units": obj.memory_units(),
                    "mem_bytes": obj.memory_bytes(),
                    "time_ms": t_ms,
                    "query_us": tq_us,
                })

        agg = {}
        for m, rows in per_method.items():
            re99 = np.array([r["rank_err_99"] for r in rows])
            rl99 = np.array([r["rel_err_99"] for r in rows])
            tm = np.array([r["time_ms"] for r in rows])
            qu = np.array([r["query_us"] for r in rows])
            agg[m] = {
                "rank_err_99_mean": float(np.mean(re99)),
                "rank_err_99_std": float(np.std(re99)),
                "rank_err_99_p25": float(np.percentile(re99, 25)),
                "rank_err_99_p50": float(np.percentile(re99, 50)),
                "rank_err_99_p75": float(np.percentile(re99, 75)),
                "rel_err_99_mean": float(np.mean(rl99)),
                "rel_err_99_std": float(np.std(rl99)),
                "rel_err_99_p25": float(np.percentile(rl99, 25)),
                "rel_err_99_p50": float(np.percentile(rl99, 50)),
                "rel_err_99_p75": float(np.percentile(rl99, 75)),
                "mem_units_mean": float(np.mean([r["mem_units"] for r in rows])),
                "mem_bytes_mean": float(np.mean([r["mem_bytes"] for r in rows])),
                "time_ms_mean": float(np.mean(tm)),
                "time_ms_std": float(np.std(tm)),
                "query_us_mean": float(np.mean(qu)),
                "query_us_std": float(np.std(qu)),
            }
        results["regimes"][reg] = agg

    # Memory-accuracy Pareto sweep on pareto_heavy_tail (consistent n_seeds=8)
    sweep_cfg = {
        "GK": [("eps=0.02", 0.02), ("eps=0.01", 0.01), ("eps=0.005", 0.005), ("eps=0.002", 0.002)],
        "KLL": [("k=32", 32), ("k=64", 64), ("k=128", 128), ("k=256", 256)],
        "DDSketch": [("a=0.05", 0.05), ("a=0.02", 0.02), ("a=0.01", 0.01), ("a=0.005", 0.005)],
    }
    for fam, params in sweep_cfg.items():
        pts = []
        for label, p in params:
            mems_b, rels, ranks = [], [], []
            for s in range(n_seeds):
                data = generate_stream("pareto_heavy_tail", n_stream, 2000 + s)
                sdata = np.sort(data)
                true_99 = float(np.quantile(sdata, 0.99))
                if fam == "GK":
                    obj = GKSketch(eps=p)
                elif fam == "KLL":
                    obj = KLLSketch(k=p, seed=s)
                else:
                    obj = DDSketch(alpha=p)
                for v in data.tolist():
                    obj.add(v)
                est = obj.quantile(0.99)
                mems_b.append(obj.memory_bytes())
                rels.append(abs(est - true_99) / max(1e-12, abs(true_99)))
                ranks.append(exact_rank_error(sdata, est, 0.99))
            pts.append({
                "param_label": label,
                "param": p,
                "mem_bytes_mean": float(np.mean(mems_b)),
                "rel_err_99_mean": float(np.mean(rels)),
                "rel_err_99_std": float(np.std(rels)),
                "rel_err_99_p25": float(np.percentile(rels, 25)),
                "rel_err_99_p50": float(np.percentile(rels, 50)),
                "rel_err_99_p75": float(np.percentile(rels, 75)),
                "rank_err_99_mean": float(np.mean(ranks)),
            })
        results["budget_sweep"][fam] = pts

    return results


def plot_benchmark(results: Dict, out_path: Path) -> None:
    plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": "#cbd5e1"})
    fig, axes = plt.subplots(2, 2, figsize=(13.6, 9.2), dpi=160)
    methods = ["P2 (3 inst)", "GK (eps=0.005)", "KLL (k=128)", "DDSketch (a=0.01)"]
    colors = ["#64748b", "#2563eb", "#059669", "#d97706"]
    regimes = ["uniform", "lognormal_skew", "pareto_heavy_tail", "bimodal_drift"]
    reg_labels = ["Uniform", "LogNormal\nSkew", "Pareto\nHeavy Tail", "Bimodal\nDrift"]
    x = np.arange(len(regimes))
    w = 0.19

    # Panel A: p99 Rank Error (Median + IQR, log scale, zero overlap)
    ax = axes[0, 0]
    for i, (m, c) in enumerate(zip(methods, colors)):
        meds = [max(1e-5, results["regimes"][r][m]["rank_err_99_p50"]) for r in regimes]
        lo = [max(0.0, meds[j] - max(1e-5, results["regimes"][r][m]["rank_err_99_p25"])) for j, r in enumerate(regimes)]
        hi = [max(0.0, max(1e-5, results["regimes"][r][m]["rank_err_99_p75"]) - meds[j]) for j, r in enumerate(regimes)]
        ax.bar(x + (i - 1.5) * w, meds, width=w, yerr=[lo, hi], color=c, label=m, capsize=2.5, alpha=0.9)
    ax.set_yscale("log")
    ax.set_ylim(1e-5, 2.0)
    ax.set_xticks(x)
    ax.set_xticklabels(reg_labels)
    ax.set_ylabel("p99 Rank Error (log, median + IQR)")
    ax.set_title("A. Tail Rank Error Across 4 Stream Regimes (n=8 seeds)")
    ax.grid(axis="y", alpha=0.25)

    # Panel B: p99 Relative Value Error (Median + IQR, log scale)
    ax = axes[0, 1]
    for i, (m, c) in enumerate(zip(methods, colors)):
        meds = [max(1e-4, results["regimes"][r][m]["rel_err_99_p50"]) for r in regimes]
        lo = [max(0.0, meds[j] - max(1e-4, results["regimes"][r][m]["rel_err_99_p25"])) for j, r in enumerate(regimes)]
        hi = [max(0.0, max(1e-4, results["regimes"][r][m]["rel_err_99_p75"]) - meds[j]) for j, r in enumerate(regimes)]
        ax.bar(x + (i - 1.5) * w, meds, width=w, yerr=[lo, hi], color=c, label=m, capsize=2.5, alpha=0.9)
    ax.set_yscale("log")
    ax.set_ylim(1e-4, 1e2)
    ax.set_xticks(x)
    ax.set_xticklabels(reg_labels)
    ax.set_ylabel("p99 Relative Error |q_hat - q|/q (log)")
    ax.set_title("B. Tail Value Relative Error (Heavy-Tail Advantage of DDSketch)")
    ax.grid(axis="y", alpha=0.25)

    # Shared figure-level legend above Panels A & B (zero overlap with bars!)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=4, frameon=True, fontsize=9)

    # Panel C: Memory (Bytes) vs p99 Relative Error Pareto (Pareto Heavy Tail, n=8 seeds)
    ax = axes[1, 0]
    fam_style = [
        ("GK", "#2563eb", "o", (-6, 7)),
        ("KLL", "#059669", "s", (6, 6)),
        ("DDSketch", "#d97706", "^", (6, -12)),
    ]
    for fam, c, mk, off in fam_style:
        pts = results["budget_sweep"][fam]
        xs = [p["mem_bytes_mean"] for p in pts]
        ys = [max(1e-4, p["rel_err_99_p50"]) for p in pts]
        lo = [max(0.0, ys[j] - max(1e-4, p["rel_err_99_p25"])) for j, p in enumerate(pts)]
        hi = [max(0.0, max(1e-4, p["rel_err_99_p75"]) - ys[j]) for j, p in enumerate(pts)]
        ax.errorbar(xs, ys, yerr=[lo, hi], marker=mk, color=c, lw=1.8, capsize=3, label=fam)
        # Annotate endpoints
        ax.annotate(pts[0]["param_label"], (xs[0], ys[0]), textcoords="offset points", xytext=off, fontsize=7.5, color=c)
        ax.annotate(pts[-1]["param_label"], (xs[-1], ys[-1]), textcoords="offset points", xytext=off, fontsize=7.5, color=c)
    # Add P2 O(1) reference point
    p2_ref = results["regimes"]["pareto_heavy_tail"]["P2 (3 inst)"]
    ax.scatter([p2_ref["mem_bytes_mean"]], [max(1e-4, p2_ref["rel_err_99_p50"])], color="#64748b", marker="D", s=65, zorder=6, label="P2 (fixed O(1))")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([200, 500, 1000, 2000, 5000, 10000])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_xlabel("Serialized Memory Footprint (Bytes, log)")
    ax.set_ylabel("p99 Relative Error (log, median + IQR)")
    ax.set_title("C. Memory-Accuracy Pareto Frontier (Pareto Heavy Tail, n=8)")
    ax.legend(fontsize=8, loc="lower left")
    ax.grid(True, which="both", alpha=0.22)

    # Panel D: Memory Footprint (Bytes) vs Ingestion Latency (Lower = Better)
    ax = axes[1, 1]
    offsets = {
        "P2 (3 inst)": (8, -10, "left"),
        "GK (eps=0.005)": (8, 5, "left"),
        "KLL (k=128)": (8, 5, "left"),
        "DDSketch (a=0.01)": (-8, 6, "right"),
    }
    for m, c in zip(methods, colors):
        d = results["regimes"]["pareto_heavy_tail"][m]
        ax.errorbar(
            d["mem_bytes_mean"], d["time_ms_mean"], yerr=d["time_ms_std"],
            fmt="o", markersize=8.5, color=c, capsize=3.5, elinewidth=1.4, zorder=5
        )
        dx, dy, ha = offsets[m]
        ax.annotate(
            f"{m}\n(q:{d['query_us_mean']:.0f}µs)",
            (d["mem_bytes_mean"], d["time_ms_mean"]),
            textcoords="offset points", xytext=(dx, dy), ha=ha, fontsize=8.0, color=c, fontweight="bold"
        )
    ax.set_xscale("log")
    ax.set_xticks([500, 1000, 2000, 5000, 10000])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.margins(x=0.22, y=0.20)
    ax.set_xlabel("Serialized Memory Footprint (Bytes, log)")
    ax.set_ylabel("15k-Item Ingestion Time (ms, mean ± SD)")
    ax.set_title("D. Memory vs Ingestion Latency (Lower = Better; Pare. Tail)")
    ax.grid(True, which="both", alpha=0.22)

    fig.suptitle("Streaming Quantile Sketches Benchmark: P² vs GK vs KLL vs DDSketch (V2)", fontsize=12.5, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    base = Path(__file__).resolve().parent.parent
    res = run_benchmark()
    (base / "results").mkdir(parents=True, exist_ok=True)
    (base / "results" / "benchmark_summary.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    plot_benchmark(res, base / "assets" / "benchmark.png")
    print("P01 V2 benchmark completed.")
