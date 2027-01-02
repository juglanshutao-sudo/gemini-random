"""Run P01 Max-Cut V2 benchmark and generate publication-grade figure."""
import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from maxcut_algos import generate_graph, maxcut_exact, maxcut_greedy, maxcut_local_search, maxcut_gw_sdp

def qstats(vals):
    a = np.asarray(vals, dtype=float)
    return {
        "med": float(np.median(a)),
        "p25": float(np.percentile(a, 25)),
        "p75": float(np.percentile(a, 75)),
        "min": float(np.min(a)),
        "opt_hit_pct": float(100.0 * np.mean(a >= 1.0 - 1e-9)),
    }

def main():
    os.makedirs("results", exist_ok=True)
    regimes = [("er", "ER (p=0.35)"), ("weighted_er", "Weighted ER"), ("spin_glass", "Spin Glass (±1)")]
    n_exact = 16
    seeds = list(range(12))
    algos = ["Greedy", "1-Flip LS (1x)", "1-Flip LS (8x)", "GW-SDP (1-round)", "GW-SDP (best-32)"]

    ratios = {rk: {a: [] for a in algos} for rk, _ in regimes}
    for rk, _ in regimes:
        for s in seeds:
            W = generate_graph(n_exact, rk, seed=100 + s)
            opt, _ = maxcut_exact(W)
            opt = max(opt, 1e-9)
            ratios[rk]["Greedy"].append(maxcut_greedy(W, seed=1000 + s)[0] / opt)
            ratios[rk]["1-Flip LS (1x)"].append(maxcut_local_search(W, 1, seed=2000 + s)[0] / opt)
            ratios[rk]["1-Flip LS (8x)"].append(maxcut_local_search(W, 8, seed=3000 + s)[0] / opt)
            gw = maxcut_gw_sdp(W, rank=8, iters=180, n_rounds=32, seed=4000 + s)
            ratios[rk]["GW-SDP (1-round)"].append(gw["single_round_val"] / opt)
            ratios[rk]["GW-SDP (best-32)"].append(gw["best_val"] / opt)

    ratios_summary = {rk: {a: qstats(ratios[rk][a]) for a in algos} for rk, _ in regimes}

    # Scaling on unweighted ER (p=0.35), 10 seeds, iso-time LS (24x) added
    ns = [20, 40, 60, 80]
    s_algos = ["Greedy", "1-Flip LS (8x)", "1-Flip LS (24x)", "GW-SDP (best-32)"]
    scale_ms = {a: {"med": [], "p25": [], "p75": []} for a in s_algos}
    scale_rel_greedy = {a: {"med": [], "p25": [], "p75": []} for a in s_algos}
    for n in ns:
        tm = {a: [] for a in s_algos}
        rl = {a: [] for a in s_algos}
        for s in range(10):
            W = generate_graph(n, "er", seed=500 + n + s)
            t0 = time.perf_counter()
            gv, _ = maxcut_greedy(W, seed=600 + s)
            tm["Greedy"].append((time.perf_counter() - t0) * 1e3)
            rl["Greedy"].append(0.0)
            for name, fn in [
                ("1-Flip LS (8x)", lambda: maxcut_local_search(W, 8, seed=700 + s)[0]),
                ("1-Flip LS (24x)", lambda: maxcut_local_search(W, 24, seed=800 + s)[0]),
                ("GW-SDP (best-32)", lambda: maxcut_gw_sdp(W, rank=8, iters=180, n_rounds=32, seed=900 + s)["best_val"]),
            ]:
                t0 = time.perf_counter()
                v = fn()
                tm[name].append((time.perf_counter() - t0) * 1e3)
                rl[name].append(100.0 * (v - gv) / max(gv, 1e-9))
        for a in s_algos:
            qs, qr = qstats(tm[a]), qstats(rl[a])
            for k in ("med", "p25", "p75"):
                scale_ms[a][k].append(qs[k])
                scale_rel_greedy[a][k].append(qr[k])

    metrics = {"n_exact": n_exact, "seeds": len(seeds), "ratios": ratios_summary, "ns": ns, "scale_ms": scale_ms, "scale_rel_greedy_pct": scale_rel_greedy}
    with open("results/maxcut_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    colors = {"Greedy": "#64748b", "1-Flip LS (1x)": "#2563eb", "1-Flip LS (8x)": "#16a34a", "1-Flip LS (24x)": "#0d9488", "GW-SDP (1-round)": "#f59e0b", "GW-SDP (best-32)": "#ea580c"}
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6), dpi=160)
    fig.suptitle("Max-Cut V2: GW-SDP (Riemannian Backtracking) vs Greedy vs 1-Flip Local Search (g22b P01)", fontsize=12, fontweight="bold")

    # Panel A: Dot + IQR plot (no truncated bars!)
    ax = axes[0]
    ax.axhline(0.87856, color="#dc2626", ls="--", lw=1.2, label="GW Expected Bound (0.87856)")
    offsets = np.linspace(-0.28, 0.28, len(algos))
    for i, a in enumerate(algos):
        xs = np.arange(len(regimes)) + offsets[i]
        meds = [ratios_summary[rk][a]["med"] for rk, _ in regimes]
        lo = [meds[j] - ratios_summary[regimes[j][0]][a]["p25"] for j in range(len(regimes))]
        hi = [ratios_summary[regimes[j][0]][a]["p75"] - meds[j] for j in range(len(regimes))]
        ax.errorbar(xs, meds, yerr=[lo, hi], fmt="o", ms=6, capsize=3, color=colors[a], label=a)
    ax.set_xticks(range(len(regimes)))
    ax.set_xticklabels([r[1] for r in regimes], fontsize=8.5)
    ax.set_ylabel("Cut / Exact OPT (N=16, Median + IQR)")
    ax.set_ylim(0.55, 1.03)
    ax.set_title("A. Ratio vs Exact OPT (12 seeds, decoupled RNG)", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25)

    # Panel B: Relative % gain over Greedy (eliminates overlap!)
    ax = axes[1]
    for a in s_algos:
        m = scale_rel_greedy[a]["med"]
        p25, p75 = scale_rel_greedy[a]["p25"], scale_rel_greedy[a]["p75"]
        ax.plot(ns, m, "-o", lw=2, ms=5, color=colors[a], label=a)
        ax.fill_between(ns, p25, p75, color=colors[a], alpha=0.14)
    ax.set_xticks(ns)
    ax.set_xlabel("Vertices N (ER, p=0.35, 10 seeds)")
    ax.set_ylabel("Cut Improvement vs Greedy (%)")
    ax.set_title("B. Normalized Cut Quality Gain (IQR)", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25)

    # Panel C: Runtime scaling with readable ticks
    ax = axes[2]
    for a in s_algos:
        m = scale_ms[a]["med"]
        p25, p75 = scale_ms[a]["p25"], scale_ms[a]["p75"]
        ax.plot(ns, m, "-s", lw=2, ms=5, color=colors[a], label=a)
        ax.fill_between(ns, p25, p75, color=colors[a], alpha=0.14)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_yticks([0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10])
    ax.get_yaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_xlabel("Vertices N (ER, p=0.35, 10 seeds)")
    ax.set_ylabel("Single-Thread Runtime (ms, Log)")
    ax.set_title("C. Runtime Scaling (Iso-Time LS 24x)", fontsize=10, fontweight="bold")
    ax.grid(alpha=0.25, which="both")

    handles, labels = [], []
    seen = set()
    for ax_i in axes:
        for h, l in zip(*ax_i.get_legend_handles_labels()):
            if l not in seen:
                seen.add(l)
                handles.append(h); labels.append(l)
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=8, frameon=True, bbox_to_anchor=(0.5, -0.04))
    plt.tight_layout(rect=[0, 0.08, 1, 0.94])
    plt.savefig("results/maxcut_benchmark.png", dpi=160, bbox_inches="tight")
    print("P01 V2 benchmark done.")

if __name__ == "__main__":
    main()
