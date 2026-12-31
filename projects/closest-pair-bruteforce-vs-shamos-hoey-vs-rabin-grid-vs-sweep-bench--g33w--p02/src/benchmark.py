import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .solvers import brute_force_cp, shamos_hoey_dc, sweep_line_x, rabin_grid_cp, generate_points

ROOT = Path(__file__).resolve().parents[1]
REGIMES = ["Uniform_Square", "Gaussian_Clusters", "Same_X_Degenerate", "Lattice_Jitter"]
COLORS = {
    "BruteForce": "#64748b",
    "ShamosHoey_DC": "#2563eb",
    "SweepLine_X": "#16a34a",
    "RabinGrid": "#ea580c",
}


def run_benchmark(n: int = 400, seeds: int = 8) -> dict:
    results_dir = ROOT / "results"
    assets_dir = ROOT / "assets"
    results_dir.mkdir(exist_ok=True)
    assets_dir.mkdir(exist_ok=True)

    rows = []
    summary = {"n": n, "seeds": seeds, "regimes": {}, "scaling_ms": {}, "scaling_iqr_ms": {}}
    order_rng = np.random.default_rng(2026)

    for reg in REGIMES:
        summary["regimes"][reg] = {}
        per_m = {k: [] for k in COLORS}
        for s in range(seeds):
            pts = generate_points(reg, n=n, seed=200 + s)
            ref = brute_force_cp(pts).dist
            m_list = [
                ("BruteForce", lambda p: brute_force_cp(p)),
                ("ShamosHoey_DC", lambda p: shamos_hoey_dc(p)),
                ("SweepLine_X", lambda p: sweep_line_x(p)),
                ("RabinGrid", lambda p, sd=s: rabin_grid_cp(p, seed=sd)),
            ]
            for idx in order_rng.permutation(len(m_list)):
                name, fn = m_list[idx]
                fn(pts)  # warmup
                r = fn(pts)
                assert abs(r.dist - ref) < 1e-9, f"Mismatch {name} {reg}: {r.dist} vs {ref}"
                per_m[name].append(r)
                rows.append({
                    "experiment": "regime",
                    "regime": reg,
                    "n": n,
                    "seed": s,
                    "method": name,
                    "dist": f"{r.dist:.8e}",
                    "dist_evals": r.dist_evals,
                    "total_ops": r.total_ops,
                    "rebuilds": r.rebuilds,
                    "wall_ms": f"{r.wall_ms:.4f}",
                })

        for name in COLORS:
            rs = per_m[name]
            ws = [r.wall_ms for r in rs]
            es = [r.dist_evals for r in rs]
            ops = [r.total_ops for r in rs]
            rbs = [r.rebuilds for r in rs]
            summary["regimes"][reg][name] = {
                "median_wall_ms": round(float(np.median(ws)), 4),
                "iqr_wall_ms": [round(float(np.percentile(ws, 25)), 4), round(float(np.percentile(ws, 75)), 4)],
                "median_evals": round(float(np.median(es)), 1),
                "iqr_evals": [round(float(np.percentile(es, 25)), 1), round(float(np.percentile(es, 75)), 1)],
                "median_total_ops": round(float(np.median(ops)), 1),
                "median_rebuilds": round(float(np.median(rbs)), 1),
            }

    # Scaling sweep across N=100..1600 with full seeds=8 + correctness checks
    ns = [100, 200, 400, 800, 1600]
    for nv in ns:
        summary["scaling_ms"][str(nv)] = {}
        summary["scaling_iqr_ms"][str(nv)] = {}
        per_m = {k: [] for k in COLORS}
        for s in range(seeds):
            pts = generate_points("Uniform_Square", n=nv, seed=900 + s)
            ref = shamos_hoey_dc(pts).dist
            m_list = [
                ("BruteForce", lambda p: brute_force_cp(p)),
                ("ShamosHoey_DC", lambda p: shamos_hoey_dc(p)),
                ("SweepLine_X", lambda p: sweep_line_x(p)),
                ("RabinGrid", lambda p, sd=s: rabin_grid_cp(p, seed=sd)),
            ]
            for name, fn in m_list:
                r = fn(pts)
                assert abs(r.dist - ref) < 1e-9, f"Scaling mismatch {name} N={nv}"
                per_m[name].append(r.wall_ms)
                rows.append({
                    "experiment": "scaling",
                    "regime": "Uniform_Square",
                    "n": nv,
                    "seed": s,
                    "method": name,
                    "dist": f"{r.dist:.8e}",
                    "dist_evals": r.dist_evals,
                    "total_ops": r.total_ops,
                    "rebuilds": r.rebuilds,
                    "wall_ms": f"{r.wall_ms:.4f}",
                })
        for name in COLORS:
            ws = per_m[name]
            summary["scaling_ms"][str(nv)][name] = round(float(np.median(ws)), 4)
            summary["scaling_iqr_ms"][str(nv)][name] = [
                round(float(np.percentile(ws, 25)), 4),
                round(float(np.percentile(ws, 75)), 4),
            ]

    with open(results_dir / "raw_trials.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["experiment", "regime", "n", "seed", "method", "dist", "dist_evals", "total_ops", "rebuilds", "wall_ms"],
        )
        w.writeheader()
        w.writerows(rows)

    with open(results_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    _plot(summary, assets_dir / "benchmark.png")
    return summary


def _plot(summary: dict, out_path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=150)
    mnames = list(COLORS.keys())
    x = np.arange(len(REGIMES))
    offsets = np.linspace(-0.27, 0.27, len(mnames))

    # Panel A: Total Primitive Ops (Dot + IQR, Log Scale)
    ax = axes[0, 0]
    for i, m in enumerate(mnames):
        meds = [summary["regimes"][r][m]["median_total_ops"] for r in REGIMES]
        ax.plot(x + offsets[i], meds, "o", markersize=6.5, color=COLORS[m], label=m)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=14, fontsize=8.5)
    ax.set_ylabel("Median Total Primitive Ops (Log)")
    ax.set_title("A. Total Operations (Sort + Filter + Distance)")
    ax.grid(axis="y", which="both", alpha=0.25)
    ax.legend(fontsize=8, loc="upper right")

    # Panel B: Wall-Clock Runtime at N=400 (Dot + IQR, Explicit Ticks)
    ax = axes[0, 1]
    for i, m in enumerate(mnames):
        meds = [summary["regimes"][r][m]["median_wall_ms"] for r in REGIMES]
        lo = [max(0.0, meds[k] - summary["regimes"][REGIMES[k]][m]["iqr_wall_ms"][0]) for k in range(len(REGIMES))]
        hi = [max(0.0, summary["regimes"][REGIMES[k]][m]["iqr_wall_ms"][1] - meds[k]) for k in range(len(REGIMES))]
        ax.errorbar(
            x + offsets[i], meds, yerr=[lo, hi], fmt="s", capsize=3, markersize=6,
            color=COLORS[m], label=m, elinewidth=1.4,
        )
    ax.set_yscale("log")
    ax.set_yticks([0.1, 0.2, 0.5, 1, 2, 5, 10, 20])
    ax.get_yaxis().set_major_formatter(matplotlib.ticker.FormatStrFormatter("%g"))
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=14, fontsize=8.5)
    ax.set_ylabel("Median Wall Time (ms, Log)")
    ax.set_title(f"B. Wall-Clock Runtime at N={summary['n']} (Median + IQR)")
    ax.grid(axis="y", which="both", alpha=0.25)
    ax.legend(fontsize=8, loc="lower right")

    # Panel C: Scaling N=100..1600 with IQR bands + R^2 + O(N)/O(N^2) guides
    ax = axes[1, 0]
    ns = np.array([int(k) for k in summary["scaling_ms"].keys()], dtype=float)
    for m in mnames:
        ys = np.array([summary["scaling_ms"][str(int(nv))][m] for nv in ns])
        q25 = np.array([summary["scaling_iqr_ms"][str(int(nv))][m][0] for nv in ns])
        q75 = np.array([summary["scaling_iqr_ms"][str(int(nv))][m][1] for nv in ns])
        lx, ly = np.log(ns), np.log(np.maximum(ys, 1e-6))
        slope, intercept = np.polyfit(lx, ly, 1)
        r2 = float(np.corrcoef(lx, ly)[0, 1] ** 2)
        ax.plot(ns, ys, marker="o", lw=1.9, color=COLORS[m], label=f"{m} (m={slope:.2f}, R²={r2:.3f})")
        ax.fill_between(ns, q25, q75, color=COLORS[m], alpha=0.14)
    # Reference slope guides
    ax.plot(ns, 0.0005 * ns, ls=":", color="#94a3b8", lw=1.1, label="O(N) guide")
    ax.plot(ns, 3e-5 * (ns ** 2), ls="--", color="#94a3b8", lw=1.1, label="O(N^2) guide")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.FormatStrFormatter("%g"))
    ax.set_xlabel("Number of Points N (Uniform_Square, 8 Seeds)")
    ax.set_ylabel("Median Runtime (ms, Log)")
    ax.set_title("C. Empirical Scaling Law with IQR Bands")
    ax.grid(True, which="both", alpha=0.22)
    ax.legend(fontsize=7.2, loc="upper left")

    # Panel D: Distance Evals across Regimes (exposing Same_X & Lattice_Jitter)
    ax = axes[1, 1]
    w = 0.19
    for i, m in enumerate(mnames):
        meds = [summary["regimes"][r][m]["median_evals"] for r in REGIMES]
        lo = [max(0.0, meds[k] - summary["regimes"][REGIMES[k]][m]["iqr_evals"][0]) for k in range(len(REGIMES))]
        hi = [max(0.0, summary["regimes"][REGIMES[k]][m]["iqr_evals"][1] - meds[k]) for k in range(len(REGIMES))]
        ax.bar(x + (i - 1.5) * w, meds, w, yerr=[lo, hi], capsize=2, color=COLORS[m], alpha=0.88, label=m)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=14, fontsize=8.5)
    ax.set_ylabel("Distance Evaluations (Log)")
    ax.set_title("D. Distance Evals (Exposing Same_X & Lattice_Jitter)")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=7.5, loc="upper right")

    fig.suptitle(
        "2D Closest-Pair Benchmark: Brute-Force vs Shamos-Hoey vs Rabin Grid vs Sweep-Line (V2)",
        fontsize=12.5, fontweight="bold",
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    s = run_benchmark()
    print(json.dumps(s, indent=2))
