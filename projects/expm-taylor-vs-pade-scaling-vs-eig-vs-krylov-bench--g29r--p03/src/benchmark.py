import json, time
from pathlib import Path
import numpy as np
from scipy.linalg import expm as scipy_expm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from expm_solvers import expm_taylor, expm_taylor_scaling, expm_pade_scaling, expm_eig, expm_arnoldi_action


def make_family(kind, n, rng):
    G = rng.normal(0.0, 1.0 / np.sqrt(n), (n, n))
    if kind == "Symmetric":
        return 0.5 * (G + G.T)
    if kind == "SkewOrthogonal":
        return 0.5 * (G - G.T)
    if kind == "NearDefective":
        J = np.diag(np.full(n, -0.5)) + np.diag(np.ones(n - 1), 1)
        J[-1, 0] = 1e-10 * (1.0 + 0.1 * abs(rng.normal()))
        return J
    if kind == "HighNorm(5x)":
        return 5.0 * G
    raise ValueError(kind)


def time_fn(fn, warmup=3, reps=20):
    for _ in range(warmup):
        fn()
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t0) * 1000.0)
    arr = np.array(ts)
    return float(np.median(arr)), float(np.percentile(arr, 25)), float(np.percentile(arr, 75))


def run_benchmark():
    families = ["Symmetric", "SkewOrthogonal", "NearDefective", "HighNorm(5x)"]
    n_acc, seeds, krylov_m = 16, 12, 16
    results = {"action_accuracy_n16": {}, "action_scaling": {}, "krylov_m": krylov_m, "seeds": seeds}

    # Apples-to-apples track: ALL 5 methods evaluated on the SAME action exp(A)v across 12 random seeds
    for kind in families:
        errs = {k: [] for k in ("Taylor(24)", "Taylor+S&S", "Pade6+S&S", "EigDecomp", f"Krylov(m={krylov_m})")}
        for sd in range(seeds):
            rng = np.random.default_rng(100 + sd)
            A = make_family(kind, n_acc, rng)
            v = rng.normal(0.0, 1.0, n_acc)
            v /= np.linalg.norm(v)
            ref_v = scipy_expm(A) @ v
            ref_norm = float(np.linalg.norm(ref_v))
            errs["Taylor(24)"].append(float(np.linalg.norm(expm_taylor(A, 24) @ v - ref_v) / ref_norm))
            errs["Taylor+S&S"].append(float(np.linalg.norm(expm_taylor_scaling(A, 18) @ v - ref_v) / ref_norm))
            errs["Pade6+S&S"].append(float(np.linalg.norm(expm_pade_scaling(A) @ v - ref_v) / ref_norm))
            errs["EigDecomp"].append(float(np.linalg.norm(expm_eig(A) @ v - ref_v) / ref_norm))
            errs[f"Krylov(m={krylov_m})"].append(float(np.linalg.norm(expm_arnoldi_action(A, v, m=krylov_m) - ref_v) / ref_norm))
        results["action_accuracy_n16"][kind] = {
            k: {
                "rel_err_median": float(np.median(vals)),
                "rel_err_q25": float(np.percentile(vals, 25)),
                "rel_err_q75": float(np.percentile(vals, 75)),
            }
            for k, vals in errs.items()
        }

    # Scaling track (same m=16, logging achieved Krylov error alongside runtime + IQR)
    for n in [16, 32, 64, 128]:
        rng = np.random.default_rng(42 + n)
        A = rng.normal(0.0, 1.0 / np.sqrt(n), (n, n))
        v = rng.normal(0.0, 1.0, n)
        v /= np.linalg.norm(v)
        ref_v = scipy_expm(A) @ v
        kry_err = float(np.linalg.norm(expm_arnoldi_action(A, v, m=krylov_m) - ref_v) / np.linalg.norm(ref_v))
        row = {"krylov_rel_err": kry_err}
        for name, fn in [
            ("Taylor+S&S", lambda A=A, v=v: expm_taylor_scaling(A, 18) @ v),
            ("Pade6+S&S", lambda A=A, v=v: expm_pade_scaling(A) @ v),
            ("EigDecomp", lambda A=A, v=v: expm_eig(A) @ v),
            (f"Krylov(m={krylov_m})", lambda A=A, v=v: expm_arnoldi_action(A, v, m=krylov_m)),
        ]:
            med, q25, q75 = time_fn(fn)
            row[name] = {"median_ms": round(med, 4), "q25_ms": round(q25, 4), "q75_ms": round(q75, 4)}
        results["action_scaling"][str(n)] = row

    out_dir = Path(__file__).resolve().parent.parent
    (out_dir / "results").mkdir(exist_ok=True)
    (out_dir / "assets").mkdir(exist_ok=True)
    (out_dir / "results" / "benchmark.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    # 2-panel figure with capped y-axis + blow-up annotation, unified m=16, IQR bands, mathtext
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.0), dpi=150)
    methods = ["Taylor(24)", "Taylor+S&S", "Pade6+S&S", "EigDecomp", f"Krylov(m={krylov_m})"]
    colors = ["#d62728", "#9467bd", "#1f77b4", "#ff7f0e", "#2ca02c"]
    x = np.arange(len(families))
    w = 0.16
    cap = 1e4
    for i, (m, c) in enumerate(zip(methods, colors)):
        raw_vals = [results["action_accuracy_n16"][k][m]["rel_err_median"] for k in families]
        plot_vals = [min(max(v, 1e-16), cap) for v in raw_vals]
        bars = axes[0].bar(x + (i - 2) * w, plot_vals, w, label=m, color=c)
        for b, rv in zip(bars, raw_vals):
            if rv > cap:
                axes[0].annotate(
                    f"{rv:.1e} ↑",
                    xy=(b.get_x() + b.get_width() / 2, cap),
                    xytext=(b.get_x() + b.get_width() / 2, cap * 0.25),
                    ha="center",
                    va="top",
                    fontsize=7.5,
                    fontweight="bold",
                    color="#111111",
                    bbox=dict(boxstyle="round,pad=0.15", fc="#fff3cd", ec="#ff7f0e", lw=0.8),
                )
    axes[0].set_yscale("log")
    axes[0].set_ylim(1e-17, 2e4)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(families, fontsize=9)
    axes[0].set_ylabel(r"Median Relative Error $\|\hat{y}-\exp(A)v\|_2 / \|\exp(A)v\|_2$")
    axes[0].set_title(r"A. Action $\exp(A)v$ Accuracy ($n=16$, 12 seeds)", fontsize=10.5, fontweight="bold")
    axes[0].grid(True, axis="y", alpha=0.3)

    ns = [16, 32, 64, 128]
    for name, c, mk in [
        ("Taylor+S&S", "#9467bd", "D"),
        ("Pade6+S&S", "#1f77b4", "o"),
        ("EigDecomp", "#ff7f0e", "s"),
        (f"Krylov(m={krylov_m})", "#2ca02c", "^"),
    ]:
        meds = [results["action_scaling"][str(n)][name]["median_ms"] for n in ns]
        q25s = [results["action_scaling"][str(n)][name]["q25_ms"] for n in ns]
        q75s = [results["action_scaling"][str(n)][name]["q75_ms"] for n in ns]
        axes[1].loglog(ns, meds, marker=mk, linewidth=2.0, color=c, label=name)
        axes[1].fill_between(ns, q25s, q75s, color=c, alpha=0.18)
    axes[1].set_xticks(ns)
    axes[1].set_xticklabels([str(n) for n in ns])
    axes[1].xaxis.set_minor_formatter(plt.NullFormatter())
    axes[1].set_xlabel("Matrix Size $n$ (log scale)")
    axes[1].set_ylabel(r"Median Runtime (ms, IQR) for $\exp(A)v$")
    axes[1].set_title(r"B. Action $\exp(A)v$ Runtime Scaling (20 reps)", fontsize=10.5, fontweight="bold")
    axes[1].grid(True, alpha=0.3)

    h0, l0 = axes[0].get_legend_handles_labels()
    fig.legend(h0, l0, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=5, frameon=True, fontsize=9)
    fig.suptitle(r"Matrix Exponential $\exp(A)v$ Benchmark (Taylor vs Taylor+S&S vs Padé[6/6]+S&S vs Eig vs Krylov)", fontsize=12, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    print("P03 V2 benchmark complete.")


if __name__ == "__main__":
    run_benchmark()
