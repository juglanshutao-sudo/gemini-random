"""Benchmark Exact EMD vs Log-Sinkhorn vs Sliced Wasserstein."""
import json
import pathlib
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ot_solvers import exact_emd_lp, sinkhorn_log, sliced_wasserstein_sq, pairwise_sq_euclidean, make_clouds


def bench_all():
    out_dir = pathlib.Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Runtime & Accuracy scaling with N (d=4, gaussian_shift, 3 seeds)
    n_list = [24, 48, 80, 128, 192]
    scaling = []
    for n in n_list:
        emd_t, sink_t, sw_t = [], [], []
        sink_rel, sw_rel = [], []
        for s in range(3):
            X, Y = make_clouds("gaussian_shift", n, 4, seed=100 + s)
            C = pairwise_sq_euclidean(X, Y)
            C_med = float(np.median(C))

            t0 = time.perf_counter()
            w_emd, _, _ = exact_emd_lp(C)
            emd_t.append((time.perf_counter() - t0) * 1e3)

            t0 = time.perf_counter()
            w_sink, _, _, _ = sinkhorn_log(C, eps=0.05 * C_med, max_iter=1000, tol=1e-6)
            sink_t.append((time.perf_counter() - t0) * 1e3)
            sink_rel.append(abs(w_sink - w_emd) / max(w_emd, 1e-12))

            t0 = time.perf_counter()
            _, w_sw_scaled = sliced_wasserstein_sq(X, Y, n_projections=256, seed=s)
            sw_t.append((time.perf_counter() - t0) * 1e3)
            sw_rel.append(abs(w_sw_scaled - w_emd) / max(w_emd, 1e-12))

        scaling.append({
            "n": n,
            "emd_ms": float(np.median(emd_t)),
            "sinkhorn_ms": float(np.median(sink_t)),
            "sw_ms": float(np.median(sw_t)),
            "sinkhorn_rel_err": float(np.mean(sink_rel)),
            "sw_scaled_rel_err": float(np.mean(sw_rel)),
        })

    # 2. Sinkhorn epsilon-accuracy-iteration tradeoff (n=80, d=4, 3 regimes)
    eps_scales = [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5]
    eps_sweep = {}
    for regime in ["gaussian_shift", "multimodal_mix", "heavy_tailed"]:
        X, Y = make_clouds(regime, 80, 4, seed=42)
        C = pairwise_sq_euclidean(X, Y)
        C_med = float(np.median(C))
        w_emd, _, _ = exact_emd_lp(C)
        rows = []
        for es in eps_scales:
            t0 = time.perf_counter()
            w_s, _, merr, iters = sinkhorn_log(C, eps=es * C_med, max_iter=2000, tol=1e-7)
            dt = (time.perf_counter() - t0) * 1e3
            rows.append({
                "eps_ratio": es,
                "rel_err": float(abs(w_s - w_emd) / max(w_emd, 1e-12)),
                "iters": int(iters),
                "marg_err": float(merr),
                "ms": float(dt),
            })
        eps_sweep[regime] = rows

    # 3. Dimensionality scaling (n=64, d in [2, 4, 8, 16, 32, 64])
    d_list = [2, 4, 8, 16, 32, 64]
    dim_rows = []
    for d in d_list:
        errs_sw, errs_sink = [], []
        for s in range(5):
            X, Y = make_clouds("gaussian_shift", 64, d, seed=200 + s)
            C = pairwise_sq_euclidean(X, Y)
            C_med = float(np.median(C))
            w_emd, _, _ = exact_emd_lp(C)
            w_s, _, _, _ = sinkhorn_log(C, eps=0.05 * C_med, max_iter=1500, tol=1e-6)
            _, w_sw_sc = sliced_wasserstein_sq(X, Y, n_projections=256, seed=s)
            errs_sink.append(abs(w_s - w_emd) / max(w_emd, 1e-12))
            errs_sw.append(abs(w_sw_sc - w_emd) / max(w_emd, 1e-12))
        dim_rows.append({
            "d": d,
            "sinkhorn_rel_err": float(np.mean(errs_sink)),
            "sw_scaled_rel_err": float(np.mean(errs_sw)),
            "sw_rel_sd": float(np.std(errs_sw, ddof=1)),
        })

    metrics = {"scaling": scaling, "eps_sweep": eps_sweep, "dim_scaling": dim_rows}
    (out_dir / "ot_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Plot 3-panel summary
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)

    # Panel 1: Runtime vs N
    ax = axes[0]
    ns = [r["n"] for r in scaling]
    ax.plot(ns, [r["emd_ms"] for r in scaling], "o-", color="#d62728", lw=2, label="Exact EMD (HiGHS LP)")
    ax.plot(ns, [r["sinkhorn_ms"] for r in scaling], "s-", color="#1f77b4", lw=2, label="Log-Sinkhorn (eps=0.05*med)")
    ax.plot(ns, [r["sw_ms"] for r in scaling], "^-", color="#2ca02c", lw=2, label="Sliced Wasserstein (256 proj)")
    ax.set_yscale("log")
    ax.set_xlabel("Sample Size N")
    ax.set_ylabel("Median Wall Time (ms, log)")
    ax.set_title("Runtime Scaling (d=4)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5, loc="upper left")

    # Panel 2: Sinkhorn eps tradeoff
    ax = axes[1]
    colors = {"gaussian_shift": "#1f77b4", "multimodal_mix": "#ff7f0e", "heavy_tailed": "#9467bd"}
    for reg, rows in eps_sweep.items():
        ax.plot([r["eps_ratio"] for r in rows], [r["rel_err"] for r in rows], "o-", color=colors[reg], lw=2, label=reg)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Regularization Ratio eps / median(C)")
    ax.set_ylabel("Relative Cost Error vs Exact EMD")
    ax.set_title("Sinkhorn Entropic Bias vs eps (N=80)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5, loc="lower right")

    # Panel 3: Dimensionality scaling of relative error
    ax = axes[2]
    ds = [r["d"] for r in dim_rows]
    ax.plot(ds, [r["sinkhorn_rel_err"] for r in dim_rows], "s-", color="#1f77b4", lw=2, label="Log-Sinkhorn (eps=0.05*med)")
    ax.errorbar(
        ds,
        [r["sw_scaled_rel_err"] for r in dim_rows],
        yerr=[r["sw_rel_sd"] for r in dim_rows],
        fmt="^-", color="#2ca02c", lw=2, capsize=3, label="d * Sliced W2^2 (256 proj)"
    )
    ax.set_xscale("log", base=2)
    ax.set_xlabel("Ambient Dimension d (log2)")
    ax.set_ylabel("Relative Error vs Exact W2^2")
    ax.set_title("Approximation Error vs Dimension (N=64)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5, loc="upper left")

    fig.suptitle("Optimal Transport Lab: Exact EMD vs Log-Domain Sinkhorn vs Sliced Wasserstein", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "ot_benchmark.png")
    plt.close(fig)
    print("P01 benchmark complete:", scaling[-1])


if __name__ == "__main__":
    bench_all()
