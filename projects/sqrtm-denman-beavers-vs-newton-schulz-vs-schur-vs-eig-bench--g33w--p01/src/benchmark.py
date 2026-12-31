import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .solvers import (
    denman_beavers_sqrtm,
    newton_schulz_sqrtm,
    schur_bjorck_sqrtm,
    eig_sqrtm,
    generate_test_matrix,
)

ROOT = Path(__file__).resolve().parents[1]
REGIMES = ["SPD_WellCond", "SPD_IllCond_1e4", "NearSingular_1e8", "NonNormal_JordanPert"]
METHODS = [
    ("DenmanBeavers", lambda A: denman_beavers_sqrtm(A, scaled=False)),
    ("ScaledDB", lambda A: denman_beavers_sqrtm(A, scaled=True)),
    ("NewtonSchulz", newton_schulz_sqrtm),
    ("SchurBjorck", schur_bjorck_sqrtm),
    ("EigDecomp", eig_sqrtm),
]
COLORS = {
    "DenmanBeavers": "#2563eb",
    "ScaledDB": "#0ea5e9",
    "NewtonSchulz": "#16a34a",
    "SchurBjorck": "#dc2626",
    "EigDecomp": "#9333ea",
}


def _timed_run(fn, A, reps: int = 3):
    fn(A)  # warmup
    times = []
    res = None
    for _ in range(reps):
        res = fn(A)
        times.append(res.wall_ms)
    res.wall_ms = float(np.median(times))
    return res


def run_benchmark(n: int = 32, seeds: int = 8) -> dict:
    results_dir = ROOT / "results"
    assets_dir = ROOT / "assets"
    results_dir.mkdir(exist_ok=True)
    assets_dir.mkdir(exist_ok=True)

    rows = []
    summary = {"n": n, "seeds": seeds, "regimes": {}, "scaling_n": {}}
    order_rng = np.random.default_rng(2026)

    for reg in REGIMES:
        summary["regimes"][reg] = {}
        per_m = {name: [] for name, _ in METHODS}
        for s in range(seeds):
            A = generate_test_matrix(reg, n=n, seed=100 + s)
            perm = order_rng.permutation(len(METHODS))
            for idx in perm:
                name, fn = METHODS[idx]
                res = _timed_run(fn, A, reps=3)
                per_m[name].append(res)
                rows.append({
                    "experiment": "regime",
                    "regime": reg,
                    "n": n,
                    "seed": s,
                    "method": name,
                    "rel_residual": f"{res.rel_residual:.6e}" if np.isfinite(res.rel_residual) else "NaN",
                    "iters": res.iters,
                    "wall_ms": f"{res.wall_ms:.4f}",
                    "converged": int(res.converged),
                    "non_finite": int(res.non_finite),
                })

        for name, _ in METHODS:
            rs = per_m[name]
            finite_res = [r.rel_residual for r in rs if np.isfinite(r.rel_residual)]
            ws = [r.wall_ms for r in rs]
            its = [r.iters for r in rs]
            conv_1e6 = sum(1 for r in rs if r.converged) / len(rs)
            conv_1e12 = sum(1 for r in rs if r.converged and r.rel_residual < 1e-12) / len(rs)
            nf_count = sum(1 for r in rs if r.non_finite)
            med_res = float(np.median(finite_res)) if finite_res else float("nan")
            iqr_res = (
                [float(np.percentile(finite_res, 25)), float(np.percentile(finite_res, 75))]
                if finite_res else [float("nan"), float("nan")]
            )
            summary["regimes"][reg][name] = {
                "median_rel_residual": med_res,
                "iqr_rel_residual": iqr_res,
                "median_wall_ms": round(float(np.median(ws)), 4),
                "iqr_wall_ms": [round(float(np.percentile(ws, 25)), 4), round(float(np.percentile(ws, 75)), 4)],
                "median_iters": round(float(np.median(its)), 2),
                "iqr_iters": [round(float(np.percentile(its, 25)), 2), round(float(np.percentile(its, 75)), 2)],
                "convergence_rate_1e6": round(conv_1e6, 3),
                "convergence_rate_1e12": round(conv_1e12, 3),
                "non_finite_count": nf_count,
                "is_direct": rs[0].is_direct,
            }

    # Matrix-size scaling on SPD_IllCond_1e4
    ns = [16, 32, 64, 96]
    for nv in ns:
        summary["scaling_n"][str(nv)] = {}
        per_m = {name: [] for name, _ in METHODS}
        for s in range(seeds):
            A = generate_test_matrix("SPD_IllCond_1e4", n=nv, seed=500 + s)
            for name, fn in METHODS:
                res = _timed_run(fn, A, reps=2)
                per_m[name].append(res.wall_ms)
                rows.append({
                    "experiment": "scaling_n",
                    "regime": "SPD_IllCond_1e4",
                    "n": nv,
                    "seed": s,
                    "method": name,
                    "rel_residual": f"{res.rel_residual:.6e}" if np.isfinite(res.rel_residual) else "NaN",
                    "iters": res.iters,
                    "wall_ms": f"{res.wall_ms:.4f}",
                    "converged": int(res.converged),
                    "non_finite": int(res.non_finite),
                })
        for name, _ in METHODS:
            ws = per_m[name]
            summary["scaling_n"][str(nv)][name] = {
                "median_wall_ms": round(float(np.median(ws)), 4),
                "iqr_wall_ms": [round(float(np.percentile(ws, 25)), 4), round(float(np.percentile(ws, 75)), 4)],
            }

    with open(results_dir / "raw_trials.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["experiment", "regime", "n", "seed", "method", "rel_residual", "iters", "wall_ms", "converged", "non_finite"],
        )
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
    offsets = np.linspace(-0.30, 0.30, len(mnames))

    # Panel A: Dot + IQR range plot of Relative Residual (log scale)
    ax = axes[0, 0]
    for i, m in enumerate(mnames):
        meds, lo, hi = [], [], []
        for r in REGIMES:
            d = summary["regimes"][r][m]
            v = d["median_rel_residual"]
            q25, q75 = d["iqr_rel_residual"]
            v = v if np.isfinite(v) else 1e0
            q25 = q25 if np.isfinite(q25) else v
            q75 = q75 if np.isfinite(q75) else v
            meds.append(max(v, 1e-16))
            lo.append(max(v - q25, 0.0))
            hi.append(max(q75 - v, 0.0))
        ax.errorbar(
            x + offsets[i], meds, yerr=[lo, hi], fmt="o", capsize=3, markersize=6,
            color=COLORS[m], label=m, elinewidth=1.4,
        )
    ax.set_yscale("log")
    ax.axhline(1e-6, color="#ef4444", ls="--", lw=1.0, alpha=0.8)
    ax.text(len(REGIMES) - 0.55, 2.2e-6, "tol=1e-6", color="#b91c1c", fontsize=8)
    ax.axhline(1e-12, color="#64748b", ls=":", lw=1.0, alpha=0.8)
    ax.text(len(REGIMES) - 0.55, 2.2e-12, "1e-12", color="#475569", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=14, fontsize=8.5)
    ax.set_ylabel("Relative Residual ||X^2 - A||_F / ||A||_F")
    ax.set_title("A. Numerical Accuracy (Median + IQR, Log Scale)")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=7.5, ncol=2, loc="upper left")

    # Panel B: Matrix-Size Scaling (SPD_IllCond_1e4) with IQR bands
    ax = axes[0, 1]
    ns = [int(k) for k in summary["scaling_n"].keys()]
    for m in mnames:
        meds = [summary["scaling_n"][str(nv)][m]["median_wall_ms"] for nv in ns]
        q25 = [summary["scaling_n"][str(nv)][m]["iqr_wall_ms"][0] for nv in ns]
        q75 = [summary["scaling_n"][str(nv)][m]["iqr_wall_ms"][1] for nv in ns]
        slope = np.polyfit(np.log(ns), np.log(np.maximum(meds, 1e-6)), 1)[0]
        ax.plot(ns, meds, marker="o", lw=1.9, color=COLORS[m], label=f"{m} (m={slope:.2f})")
        ax.fill_between(ns, q25, q75, color=COLORS[m], alpha=0.14)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlabel("Matrix Dimension N (SPD_IllCond_1e4)")
    ax.set_ylabel("Median Wall Time (ms, Log Scale)")
    ax.set_title("B. Runtime Scaling Across N=16..96 (Median + IQR)")
    ax.grid(True, which="both", alpha=0.22)
    ax.legend(fontsize=7.5, loc="upper left")

    # Panel C: Iterations to Convergence (hatched direct methods + IQR)
    ax = axes[1, 0]
    w = 0.16
    for i, m in enumerate(mnames):
        meds = [summary["regimes"][r][m]["median_iters"] for r in REGIMES]
        lo = [max(0.0, meds[k] - summary["regimes"][REGIMES[k]][m]["iqr_iters"][0]) for k in range(len(REGIMES))]
        hi = [max(0.0, summary["regimes"][REGIMES[k]][m]["iqr_iters"][1] - meds[k]) for k in range(len(REGIMES))]
        is_dir = summary["regimes"][REGIMES[0]][m]["is_direct"]
        ax.bar(
            x + (i - 2.0) * w, meds, w, yerr=[lo, hi], capsize=2,
            color=COLORS[m], alpha=0.88, hatch="//" if is_dir else None,
            edgecolor="#1e293b" if is_dir else None,
            label=f"{m} (direct)" if is_dir else m,
        )
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=14, fontsize=8.5)
    ax.set_ylabel("Iterations (Direct = 1 Pass, Hatched)")
    ax.set_title("C. Iteration Count vs Direct Solvers (Median + IQR)")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=7.2, ncol=2, loc="upper left")

    # Panel D: Wall-Clock Runtime at N=32 (Dot + IQR, Log Scale)
    ax = axes[1, 1]
    for i, m in enumerate(mnames):
        meds = [summary["regimes"][r][m]["median_wall_ms"] for r in REGIMES]
        lo = [max(0.0, meds[k] - summary["regimes"][REGIMES[k]][m]["iqr_wall_ms"][0]) for k in range(len(REGIMES))]
        hi = [max(0.0, summary["regimes"][REGIMES[k]][m]["iqr_wall_ms"][1] - meds[k]) for k in range(len(REGIMES))]
        ax.errorbar(
            x + offsets[i], meds, yerr=[lo, hi], fmt="s", capsize=3, markersize=6,
            color=COLORS[m], label=m, elinewidth=1.4,
        )
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=14, fontsize=8.5)
    ax.set_ylabel("Median Wall Time (ms, Log Scale)")
    ax.set_title(f"D. Wall-Clock Runtime at N={summary['n']} (Warmup + 3 Reps)")
    ax.grid(axis="y", which="both", alpha=0.25)
    ax.legend(fontsize=7.5, ncol=2, loc="lower right")

    fig.suptitle(
        "Principal Matrix Square Root: Denman-Beavers vs Newton-Schulz vs Schur-Bjorck vs EigDecomp (V2)",
        fontsize=12.5, fontweight="bold",
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    s = run_benchmark()
    print(json.dumps(s, indent=2))
