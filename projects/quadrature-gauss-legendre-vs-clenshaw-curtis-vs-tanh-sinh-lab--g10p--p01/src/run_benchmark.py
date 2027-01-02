"""Run P01 Quadrature V2 benchmark separating rule setup vs eval time and honoring closed-rule singularities."""
from __future__ import annotations
import json
import math
import pathlib
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from quadrature import (
    simpson_nodes_weights,
    gauss_legendre_nodes_weights,
    clenshaw_curtis_nodes_weights,
    tanh_sinh_nodes_weights,
    eval_on_rule,
    eval_tanh_sinh_rule,
    get_benchmarks,
)

RESULTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def main():
    benchmarks = get_benchmarks()
    ns = [9, 17, 33, 65, 129, 257]
    repeats = 25

    # Precompute rules & measure one-time setup_ms honestly
    rules = {}
    setup_ms = {}
    for n in ns:
        for name, fn in [
            ("Simpson", simpson_nodes_weights),
            ("Gauss-Legendre", gauss_legendre_nodes_weights),
            ("Clenshaw-Curtis", clenshaw_curtis_nodes_weights),
            ("Tanh-Sinh (DE)", tanh_sinh_nodes_weights),
        ]:
            _ = fn(n)
            ts = []
            for _ in range(9):
                t0 = time.perf_counter()
                res = fn(n)
                ts.append((time.perf_counter() - t0) * 1000.0)
            rules[(name, n)] = res
            setup_ms[(name, n)] = float(np.median(ts))

    methods = ["Simpson", "Gauss-Legendre", "Clenshaw-Curtis", "Tanh-Sinh (DE)"]
    records = []
    for bname, (fn, a, b, exact, _label) in benchmarks.items():
        for mname in methods:
            for n in ns:
                rule = rules[(mname, n)]
                if mname == "Tanh-Sinh (DE)":
                    ev = lambda: eval_tanh_sinh_rule(fn, a, b, *rule)
                else:
                    ev = lambda: eval_on_rule(fn, a, b, *rule)
                val = ev()
                eval_times = []
                for _ in range(repeats):
                    t0 = time.perf_counter()
                    val = ev()
                    eval_times.append((time.perf_counter() - t0) * 1000.0)
                err = abs(val - exact) if math.isfinite(val) else None
                records.append({
                    "benchmark": bname,
                    "method": mname,
                    "n": n,
                    "estimate": val if math.isfinite(val) else "inf",
                    "exact": exact,
                    "abs_err": err,
                    "diverged": err is None,
                    "setup_ms_median": setup_ms[(mname, n)],
                    "eval_ms_median": float(np.median(eval_times)),
                    "eval_ms_iqr": float(np.percentile(eval_times, 75) - np.percentile(eval_times, 25)),
                })

    (RESULTS_DIR / "quadrature_metrics.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")

    colors = {"Simpson": "#e63946", "Gauss-Legendre": "#1d3557", "Clenshaw-Curtis": "#2a9d8f", "Tanh-Sinh (DE)": "#f4a261"}
    markers = {"Simpson": "^", "Gauss-Legendre": "o", "Clenshaw-Curtis": "s", "Tanh-Sinh (DE)": "D"}

    fig, axes = plt.subplots(1, 3, figsize=(16.8, 5.4), dpi=160)
    fig.suptitle("Numerical Quadrature Lab (V2): Simpson vs Gauss-Legendre vs Clenshaw-Curtis (FFT) vs Tanh-Sinh (DE)", fontsize=12.8, fontweight="bold", y=0.98)

    for idx, (ax, (bname, (_fn, _a, _b, _exact, title))) in enumerate(zip(axes, benchmarks.items())):
        for mname in methods:
            sub = [r for r in records if r["benchmark"] == bname and r["method"] == mname and not r["diverged"]]
            if not sub:
                continue
            xs = [r["n"] for r in sub]
            ys = [max(r["abs_err"], 1e-16) for r in sub]
            ax.loglog(xs, ys, color=colors[mname], marker=markers[mname], lw=2.1, markersize=6.0, label=mname)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Quadrature Nodes n (log)")
        ax.set_ylabel("Absolute Error |I_n - I_exact| (log)")
        ax.set_xticks(ns)
        ax.set_xticklabels([str(x) for x in ns], fontsize=8.5)
        ax.set_ylim(5e-17, 2.5)
        ax.grid(True, which="both", alpha=0.25)
        if idx == 1:
            ax.text(
                0.04, 0.08,
                "Closed rules (Simpson, CC):\nEvaluate f(0)=inf (divergent;\nnot plotted on finite axis)",
                transform=ax.transAxes, fontsize=8.2,
                bbox=dict(boxstyle="round,pad=0.35", facecolor="#fff3cd", edgecolor="#d4a017", alpha=0.95),
            )
            ax.legend(frameon=True, fontsize=8.5, loc="upper right")
        else:
            ax.legend(frameon=True, fontsize=8.5, loc="lower left")

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "quadrature_benchmark.png", dpi=160)
    plt.close(fig)

    print("Saved P01 V2 quadrature benchmark")
    for bname in benchmarks:
        print(f"--- {bname} (n=65, cached rule) ---")
        for r in records:
            if r["benchmark"] == bname and r["n"] == 65:
                es = f"{r['abs_err']:.3e}" if not r["diverged"] else "INF (closed)"
                print(f"  {r['method']:16s} err={es:12s} setup={r['setup_ms_median']:.3f}ms eval={r['eval_ms_median']:.4f}ms")


if __name__ == "__main__":
    main()
