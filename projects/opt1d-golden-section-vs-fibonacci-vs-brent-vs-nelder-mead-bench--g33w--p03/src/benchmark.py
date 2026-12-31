import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .solvers import golden_section, fibonacci_search, brent_minimize, nelder_mead_1d, make_objective

ROOT = Path(__file__).resolve().parents[1]
REGIMES = ["Smooth_Quadratic", "Kinked_Abs", "Boundary_Near", "Skewed_Exp"]
METHODS = [
    ("GoldenSection", golden_section),
    ("Fibonacci", fibonacci_search),
    ("BrentParabolic", brent_minimize),
    ("NelderMead_1D", nelder_mead_1d),
]
COLORS = {
    "GoldenSection": "#64748b",
    "Fibonacci": "#2563eb",
    "BrentParabolic": "#16a34a",
    "NelderMead_1D": "#ea580c",
}


def run_benchmark(seeds: int = 10, tol: float = 1e-8) -> dict:
    results_dir = ROOT / "results"
    assets_dir = ROOT / "assets"
    results_dir.mkdir(exist_ok=True)
    assets_dir.mkdir(exist_ok=True)

    rows = []
    summary = {"seeds": seeds, "tol": tol, "regimes": {}, "tol_sweep": {}, "paired_brent_ratio": {}}

    for reg in REGIMES:
        summary["regimes"][reg] = {}
        per_m = {name: [] for name, _ in METHODS}
        for s in range(seeds):
            rng = np.random.default_rng(300 + s)
            xs = float(rng.uniform(-1.5, 1.5))
            f, a, b, true_x = make_objective(reg, xs)
            for name, fn in METHODS:
                r = fn(f, a, b, tol=tol)
                x_err = abs(r.x_best - true_x)
                per_m[name].append((r, x_err))
                rows.append({
                    "experiment": "regime",
                    "regime": reg,
                    "tol": tol,
                    "seed": s,
                    "method": name,
                    "fevals": r.fevals,
                    "x_err": f"{x_err:.6e}",
                    "wall_ms": f"{r.wall_ms:.4f}",
                })

        # Paired seed-level ratio fevals(GoldenSection) / fevals(BrentParabolic)
        ratios = [
            per_m["GoldenSection"][s][0].fevals / max(per_m["BrentParabolic"][s][0].fevals, 1)
            for s in range(seeds)
        ]
        summary["paired_brent_ratio"][reg] = {
            "median": round(float(np.median(ratios)), 3),
            "iqr": [round(float(np.percentile(ratios, 25)), 3), round(float(np.percentile(ratios, 75)), 3)],
        }

        for name, _ in METHODS:
            rs = per_m[name]
            evs = [x[0].fevals for x in rs]
            errs = [x[1] for x in rs]
            ws = [x[0].wall_ms for x in rs]
            summary["regimes"][reg][name] = {
                "median_fevals": round(float(np.median(evs)), 1),
                "iqr_fevals": [round(float(np.percentile(evs, 25)), 1), round(float(np.percentile(evs, 75)), 1)],
                "p90_fevals": round(float(np.percentile(evs, 90)), 1),
                "all_fevals": evs,
                "median_x_err": float(np.median(errs)),
                "iqr_x_err": [float(np.percentile(errs, 25)), float(np.percentile(errs, 75))],
                "median_wall_ms": round(float(np.median(ws)), 4),
            }

    # Harmonized tol_sweep with seeds=10 + IQR + raw CSV logging
    tols = [1e-2, 1e-4, 1e-6, 1e-8, 1e-10]
    for tv in tols:
        key = f"{tv:.0e}"
        summary["tol_sweep"][key] = {}
        for name, fn in METHODS:
            evs, errs = [], []
            for s in range(seeds):
                xs = float(np.random.default_rng(400 + s).uniform(-1.2, 1.2))
                f, a, b, true_x = make_objective("Skewed_Exp", xs)
                r = fn(f, a, b, tol=tv)
                x_err = abs(r.x_best - true_x)
                evs.append(r.fevals)
                errs.append(x_err)
                rows.append({
                    "experiment": "tol_sweep",
                    "regime": "Skewed_Exp",
                    "tol": tv,
                    "seed": s,
                    "method": name,
                    "fevals": r.fevals,
                    "x_err": f"{x_err:.6e}",
                    "wall_ms": f"{r.wall_ms:.4f}",
                })
            summary["tol_sweep"][key][name] = {
                "median_fevals": round(float(np.median(evs)), 1),
                "iqr_fevals": [round(float(np.percentile(evs, 25)), 1), round(float(np.percentile(evs, 75)), 1)],
                "median_x_err": float(np.median(errs)),
            }

    with open(results_dir / "raw_trials.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["experiment", "regime", "tol", "seed", "method", "fevals", "x_err", "wall_ms"])
        w.writeheader()
        w.writerows(rows)

    with open(results_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    _plot(summary, assets_dir / "benchmark.png")
    return summary


def _plot(summary: dict, out_path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=150)
    mnames = [m[0] for m in METHODS]
    x = np.arange(len(REGIMES))
    w = 0.19
    offsets = np.linspace(-0.27, 0.27, len(mnames))

    # Panel A: Function Evals + Jittered Seed Points
    ax = axes[0, 0]
    rng = np.random.default_rng(7)
    for i, m in enumerate(mnames):
        meds = [summary["regimes"][r][m]["median_fevals"] for r in REGIMES]
        lo = [max(0.0, meds[k] - summary["regimes"][REGIMES[k]][m]["iqr_fevals"][0]) for k in range(len(REGIMES))]
        hi = [max(0.0, summary["regimes"][REGIMES[k]][m]["iqr_fevals"][1] - meds[k]) for k in range(len(REGIMES))]
        xs_pos = x + (i - 1.5) * w
        ax.bar(xs_pos, meds, w, yerr=[lo, hi], capsize=2.5, color=COLORS[m], alpha=0.82, label=m)
        for k, r in enumerate(REGIMES):
            pts = summary["regimes"][r][m]["all_fevals"]
            jitter = rng.uniform(-0.04, 0.04, size=len(pts))
            ax.scatter(np.full(len(pts), xs_pos[k]) + jitter, pts, s=11, color="#0f172a", alpha=0.45, zorder=4)
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=14, fontsize=8.5)
    ax.set_ylabel("Function Evaluations (Median + IQR + Seeds)")
    ax.set_title("A. Evaluation Efficiency at tol=1e-8")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=8, loc="upper right")

    # Panel B: Final Solution Error (Dot + IQR, Log Scale)
    ax = axes[0, 1]
    for i, m in enumerate(mnames):
        meds = [max(summary["regimes"][r][m]["median_x_err"], 1e-15) for r in REGIMES]
        lo = [max(0.0, meds[k] - summary["regimes"][REGIMES[k]][m]["iqr_x_err"][0]) for k in range(len(REGIMES))]
        hi = [max(0.0, summary["regimes"][REGIMES[k]][m]["iqr_x_err"][1] - meds[k]) for k in range(len(REGIMES))]
        ax.errorbar(
            x + offsets[i], meds, yerr=[lo, hi], fmt="o", capsize=3, markersize=6,
            color=COLORS[m], label=m, elinewidth=1.4,
        )
    ax.set_yscale("log")
    ax.axhline(1e-8, color="#ef4444", ls="--", lw=1.0)
    ax.text(len(REGIMES) - 0.95, 1.15e-8, "tol=1e-8", color="#b91c1c", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=14, fontsize=8.5)
    ax.set_ylabel("Final |x_best - x*| (Log Scale)")
    ax.set_title("B. Final Solution Error (Median + IQR)")
    ax.grid(axis="y", which="both", alpha=0.25)
    ax.legend(fontsize=8, loc="upper left")

    # Panel C: Tolerance Sweep with IQR Bands (Skewed_Exp, 10 Seeds)
    ax = axes[1, 0]
    tkeys = list(summary["tol_sweep"].keys())
    tvals = [float(k) for k in tkeys]
    for m in mnames:
        ys = [summary["tol_sweep"][k][m]["median_fevals"] for k in tkeys]
        q25 = [summary["tol_sweep"][k][m]["iqr_fevals"][0] for k in tkeys]
        q75 = [summary["tol_sweep"][k][m]["iqr_fevals"][1] for k in tkeys]
        ax.plot(tvals, ys, marker="o", lw=1.9, color=COLORS[m], label=m)
        ax.fill_between(tvals, q25, q75, color=COLORS[m], alpha=0.14)
    ax.set_xscale("log")
    ax.invert_xaxis()
    ax.set_xlabel("Target Tolerance (Log, Tighter ->)")
    ax.set_ylabel("Median Function Evaluations")
    ax.set_title("C. Tolerance Sweep on Skewed_Exp (10 Seeds, IQR)")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8, loc="upper left")

    # Panel D: Paired-Seed Median + IQR Brent Eval Reduction vs Golden-Section
    ax = axes[1, 1]
    ratios = [summary["paired_brent_ratio"][r]["median"] for r in REGIMES]
    lo = [max(0.0, ratios[k] - summary["paired_brent_ratio"][REGIMES[k]]["iqr"][0]) for k in range(len(REGIMES))]
    hi = [max(0.0, summary["paired_brent_ratio"][REGIMES[k]]["iqr"][1] - ratios[k]) for k in range(len(REGIMES))]
    bars = ax.bar(x, ratios, yerr=[lo, hi], capsize=3.5, color="#16a34a", alpha=0.86, width=0.52)
    for bar, rv, h in zip(bars, ratios, hi):
        ax.text(bar.get_x() + bar.get_width() / 2, rv + h + 0.15, f"{rv:.2f}x", ha="center", fontsize=8.5, fontweight="bold")
    ax.axhline(1.0, color="#64748b", ls="--", lw=1.0)
    ax.text(len(REGIMES) - 0.55, 1.12, "1x parity", color="#475569", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=14, fontsize=8.5)
    ax.set_ylim(0, max(ratios) * 1.18)
    ax.set_ylabel("Paired fevals(GoldenSection) / fevals(Brent)")
    ax.set_title("D. Brent Evaluation Reduction (Paired Median + IQR)")
    ax.grid(axis="y", alpha=0.25)

    fig.suptitle(
        "1D Derivative-Free Optimization: Golden-Section vs Fibonacci vs Brent vs Nelder-Mead (V2)",
        fontsize=12.5, fontweight="bold",
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    s = run_benchmark()
    print(json.dumps(s, indent=2))
