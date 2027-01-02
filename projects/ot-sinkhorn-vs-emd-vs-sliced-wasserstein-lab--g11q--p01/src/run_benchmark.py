"""V2 Benchmark: Exact EMD (Assignment & HiGHS LP) vs Log-Sinkhorn vs Sinkhorn Divergence vs Sliced Wasserstein."""
import json
import pathlib
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ot_solvers import (
    exact_emd_lp,
    sinkhorn_log,
    sinkhorn_divergence_log,
    sliced_wasserstein_sq,
    pairwise_sq_euclidean,
    make_clouds,
)


def _iqr_stats(vals):
    arr = np.asarray(vals, dtype=np.float64)
    return {
        "median": float(np.median(arr)),
        "p25": float(np.percentile(arr, 25)),
        "p75": float(np.percentile(arr, 75)),
    }


def bench_all():
    out_dir = pathlib.Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Warmup all solvers to eliminate cold-start artifacts
    Xw, Yw = make_clouds("gaussian_shift", 32, 4, seed=999)
    Cw = pairwise_sq_euclidean(Xw, Yw)
    exact_emd_lp(Cw, use_assignment_fastpath=True)
    exact_emd_lp(Cw, use_assignment_fastpath=False)
    sinkhorn_log(Cw, eps=0.05 * float(np.median(Cw)), max_iter=200)
    sinkhorn_divergence_log(Xw, Yw, eps=0.05 * float(np.median(Cw)), max_iter=200)
    sliced_wasserstein_sq(Xw, Yw, n_projections=64, seed=0)

    # 1. Runtime scaling with N (d=4, 7 seeds, warmed)
    n_list = [24, 48, 80, 128, 192]
    scaling = []
    for n in n_list:
        assign_t, lp_t, sink_t, div_t, sw_t = [], [], [], [], []
        for s in range(7):
            X, Y = make_clouds("gaussian_shift", n, 4, seed=100 + s)
            C = pairwise_sq_euclidean(X, Y)
            C_med = float(np.median(C))

            t0 = time.perf_counter()
            exact_emd_lp(C, use_assignment_fastpath=True)
            assign_t.append((time.perf_counter() - t0) * 1e3)

            if n <= 80:
                t0 = time.perf_counter()
                exact_emd_lp(C, use_assignment_fastpath=False)
                lp_t.append((time.perf_counter() - t0) * 1e3)

            t0 = time.perf_counter()
            sinkhorn_log(C, eps=0.05 * C_med, max_iter=1500, tol=1e-6)
            sink_t.append((time.perf_counter() - t0) * 1e3)

            t0 = time.perf_counter()
            sinkhorn_divergence_log(X, Y, eps=0.05 * C_med, max_iter=1500, tol=1e-6)
            div_t.append((time.perf_counter() - t0) * 1e3)

            t0 = time.perf_counter()
            sliced_wasserstein_sq(X, Y, n_projections=256, seed=s)
            sw_t.append((time.perf_counter() - t0) * 1e3)

        scaling.append({
            "n": n,
            "emd_assign": _iqr_stats(assign_t),
            "emd_lp": _iqr_stats(lp_t) if lp_t else None,
            "sinkhorn": _iqr_stats(sink_t),
            "sinkhorn_div": _iqr_stats(div_t),
            "sw": _iqr_stats(sw_t),
        })

    # 2. Biased Sinkhorn vs Debiased Sinkhorn Divergence across eps (N=64, d=4, 5 seeds)
    eps_scales = [0.01, 0.025, 0.05, 0.1, 0.25, 0.5]
    eps_sweep = {}
    for regime in ["gaussian_shift", "multimodal_mix"]:
        rows = []
        for es in eps_scales:
            err_b, err_d, convs = [], [], []
            for s in range(5):
                X, Y = make_clouds(regime, 64, 4, seed=40 + s)
                C = pairwise_sq_euclidean(X, Y)
                C_med = float(np.median(C))
                w_emd, _, _ = exact_emd_lp(C)
                w_s, _, _, _, c1 = sinkhorn_log(C, eps=es * C_med, max_iter=3000, tol=1e-6)
                w_d, _, _, c2 = sinkhorn_divergence_log(X, Y, eps=es * C_med, max_iter=3000, tol=1e-6)
                err_b.append(abs(w_s - w_emd) / max(w_emd, 1e-12))
                err_d.append(abs(w_d - w_emd) / max(w_emd, 1e-12))
                convs.append(c1 and c2)
            rows.append({
                "eps_ratio": es,
                "biased_rel_err": _iqr_stats(err_b),
                "debiased_rel_err": _iqr_stats(err_d),
                "all_converged": all(convs),
            })
        eps_sweep[regime] = rows

    # 3. Dimensionality scaling (N=64, d in [2..64], 7 seeds): Sinkhorn vs Sinkhorn Divergence vs SW2 rank correlation
    d_list = [2, 4, 8, 16, 32, 64]
    dim_rows = []
    for d in d_list:
        eb, ed, esw = [], [], []
        for s in range(7):
            X, Y = make_clouds("gaussian_shift", 64, d, seed=200 + s)
            C = pairwise_sq_euclidean(X, Y)
            C_med = float(np.median(C))
            w_emd, _, _ = exact_emd_lp(C)
            w_s, _, _, _, _ = sinkhorn_log(C, eps=0.05 * C_med, max_iter=2000, tol=1e-6)
            w_d, _, _, _ = sinkhorn_divergence_log(X, Y, eps=0.05 * C_med, max_iter=2000, tol=1e-6)
            raw_sw, scaled_sw = sliced_wasserstein_sq(X, Y, n_projections=256, seed=s)
            eb.append(abs(w_s - w_emd) / max(w_emd, 1e-12))
            ed.append(abs(w_d - w_emd) / max(w_emd, 1e-12))
            esw.append(abs(scaled_sw - w_emd) / max(w_emd, 1e-12))
        dim_rows.append({
            "d": d,
            "biased": _iqr_stats(eb),
            "debiased": _iqr_stats(ed),
            "sw_scaled": _iqr_stats(esw),
        })

    metrics = {"scaling": scaling, "eps_sweep": eps_sweep, "dim_scaling": dim_rows}
    (out_dir / "ot_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # 3-panel plot with shared top legend and zero occlusion
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.1), dpi=160)

    # Panel 1: Runtime vs N (log2 x, log10 y, median + IQR shading)
    ax = axes[0]
    ns = [r["n"] for r in scaling]
    for key, label, col, fmt in [
        ("emd_lp", "Exact EMD (HiGHS LP, N<=80)", "#9467bd", "v--"),
        ("sinkhorn_div", "Sinkhorn Divergence (3x OT)", "#ff7f0e", "D-"),
        ("sinkhorn", "Log-Sinkhorn (biased OT)", "#1f77b4", "s-"),
        ("emd_assign", "Exact EMD (Assignment, uniform)", "#d62728", "o-"),
        ("sw", "Sliced Wasserstein (256 proj)", "#2ca02c", "^-"),
    ]:
        xs = [r["n"] for r in scaling if r[key] is not None]
        med = [r[key]["median"] for r in scaling if r[key] is not None]
        p25 = [r[key]["p25"] for r in scaling if r[key] is not None]
        p75 = [r[key]["p75"] for r in scaling if r[key] is not None]
        ax.plot(xs, med, fmt, color=col, lw=2, label=label)
        ax.fill_between(xs, p25, p75, color=col, alpha=0.14)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_xticklabels([str(x) for x in ns])
    ax.set_xlabel("Sample Size N")
    ax.set_ylabel("Wall Time (ms, median & IQR)")
    ax.set_title("Runtime Scaling (d=4, warmed, 7 seeds)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.6, loc="upper left", framealpha=0.9)

    # Panel 2: Biased vs Debiased Sinkhorn across eps
    ax = axes[1]
    for reg, col, pretty in [("gaussian_shift", "#1f77b4", "Gaussian Shift"), ("multimodal_mix", "#d62728", "Multimodal Mix")]:
        rows = eps_sweep[reg]
        xs = [r["eps_ratio"] for r in rows]
        yb = [r["biased_rel_err"]["median"] for r in rows]
        yd = [r["debiased_rel_err"]["median"] for r in rows]
        ax.plot(xs, yb, "o--", color=col, lw=1.8, alpha=0.75, label=f"{pretty} (Biased OT)")
        ax.plot(xs, yd, "s-", color=col, lw=2.2, label=f"{pretty} (Debiased S_eps)")
        # Flag any non-converged points with open white center
        for r in rows:
            if not r["all_converged"]:
                ax.scatter([r["eps_ratio"]], [r["debiased_rel_err"]["median"]], s=45, facecolors="white", edgecolors=col, zorder=5)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Regularization Ratio eps / median(C)")
    ax.set_ylabel("Relative Error vs Exact W2^2")
    ax.set_title("Entropic Bias Removal: OT_eps vs S_eps (N=64)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.6, loc="lower right", framealpha=0.9)

    # Panel 3: Dimensionality scaling (symmetric IQR shading for all 3 curves)
    ax = axes[2]
    ds = [r["d"] for r in dim_rows]
    for key, label, col, fmt in [
        ("sw_scaled", "d * Sliced W2^2 (isotropic scale)", "#2ca02c", "^-"),
        ("biased", "Log-Sinkhorn Biased (eps=0.05*med)", "#1f77b4", "s--"),
        ("debiased", "Sinkhorn Divergence S_eps (debiased)", "#ff7f0e", "D-"),
    ]:
        med = [r[key]["median"] for r in dim_rows]
        p25 = [r[key]["p25"] for r in dim_rows]
        p75 = [r[key]["p75"] for r in dim_rows]
        ax.plot(ds, med, fmt, color=col, lw=2, label=label)
        ax.fill_between(ds, p25, p75, color=col, alpha=0.14)
    ax.set_xscale("log", base=2)
    ax.set_xticks(ds)
    ax.set_xticklabels([str(x) for x in ds])
    ax.set_xlabel("Ambient Dimension d")
    ax.set_ylabel("Relative Error vs Exact W2^2 (median & IQR)")
    ax.set_title("High-Dim Approximation Error (N=64, 7 seeds)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.6, loc="upper left", framealpha=0.9)

    fig.suptitle("Optimal Transport Lab (V2): Exact EMD vs Biased Sinkhorn vs Sinkhorn Divergence vs SW2", fontsize=12.2, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "ot_benchmark.png")
    plt.close(fig)
    print("P01 V2 complete:", scaling[-1]["emd_assign"]["median"], "ms assign vs", scaling[-1]["sinkhorn"]["median"], "ms sinkhorn")


if __name__ == "__main__":
    bench_all()
