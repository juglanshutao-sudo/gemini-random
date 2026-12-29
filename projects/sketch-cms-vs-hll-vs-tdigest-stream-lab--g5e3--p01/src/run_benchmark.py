"""V2 multi-seed, strictly memory-budgeted streaming sketch benchmark."""
from __future__ import annotations
import csv
import json
import math
import pathlib
from collections import Counter
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from stream_sketches import CountMinSketch, SpaceSaving, HyperLogLog, TDigest, ReservoirSampler

OUT = pathlib.Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(parents=True, exist_ok=True)


def run():
    n_stream = 25000
    n_seeds = 5
    budgets_kb = [2, 4, 8, 16]

    # 1. Heavy-hitter frequency (5 seeds, Zipf 1.15, matched total byte budget including heap)
    freq_rows = []
    for kb in budgets_kb:
        b = kb * 1024
        depth = 4
        width = max(16, b // (depth * 4))
        # SpaceSaving peak memory = cap * (24 + 2*16) = cap * 56 B
        ss_cap = max(16, b // 56)
        errs = {"CMS": [], "CMS-CU": [], "SpaceSaving": []}
        for s in range(n_seeds):
            rng = np.random.default_rng(2026 + s)
            stream = [int(min(x, 25000)) for x in rng.zipf(1.15, size=n_stream)]
            exact = Counter(stream)
            top50 = [k for k, _ in exact.most_common(50)]
            cms = CountMinSketch(width, depth, conservative=False, seed_offset=s)
            cms_cu = CountMinSketch(width, depth, conservative=True, seed_offset=s)
            ss = SpaceSaving(ss_cap)
            for item in stream:
                cms.update(item)
                cms_cu.update(item)
                ss.update(item)
            for name, est in [("CMS", cms), ("CMS-CU", cms_cu), ("SpaceSaving", ss)]:
                errs[name].append(float(np.mean([abs(est.query(k) - exact[k]) / exact[k] for k in top50])))
        for name in ("CMS", "CMS-CU", "SpaceSaving"):
            freq_rows.append({
                "task": "heavy_hitter_freq",
                "budget_kb": kb,
                "algorithm": name,
                "metric_name": "top50_mean_rel_err",
                "mean": round(float(np.mean(errs[name])), 6),
                "sd": round(float(np.std(errs[name])), 6),
            })

    # 2. HyperLogLog cardinality (5 independent streams + seeds vs theoretical 1.04/sqrt(m))
    hll_rows = []
    for p in [6, 8, 10, 12]:
        errs = []
        for s in range(n_seeds):
            rng = np.random.default_rng(3000 + s)
            stream = [int(min(x, 25000)) for x in rng.zipf(1.15, size=n_stream)]
            true_card = len(set(stream))
            hll = HyperLogLog(precision=p, seed=s)
            for item in stream:
                hll.add(item)
            errs.append(abs(hll.count() - true_card) / true_card)
        hll_rows.append({
            "task": "cardinality",
            "budget_kb": round((1 << p) / 1024.0, 3),
            "algorithm": f"HLL(p={p})",
            "metric_name": "cardinality_rel_err",
            "mean": round(float(np.mean(errs)), 5),
            "sd": round(float(np.std(errs)), 5),
        })

    # 3. Tail quantiles p99.9 (5 seeds, Pareto alpha=2.2, TDigest total memory = centroids + buffer <= b)
    q_rows = []
    for kb in budgets_kb:
        b = kb * 1024
        # Allocate 65% to centroids (16B each), 35% to staging buffer (8B each)
        comp = max(20.0, (b * 0.65) / 16.0)
        buf_lim = max(16, int((b * 0.35) // 8))
        res_k = max(32, b // 8)
        errs = {"t-Digest": [], "Reservoir": []}
        for s in range(n_seeds):
            rng = np.random.default_rng(4000 + s)
            vals = (rng.pareto(2.2, size=n_stream) + 1.0).tolist()
            exact_p999 = float(np.quantile(vals, 0.999))
            td = TDigest(compression=comp, buffer_limit=buf_lim)
            rs = ReservoirSampler(k=res_k, seed=100 + s * 17 + kb)
            for v in vals:
                td.add(v)
                rs.add(v)
            errs["t-Digest"].append(abs(td.quantile(0.999) - exact_p999) / exact_p999)
            errs["Reservoir"].append(abs(rs.quantile(0.999) - exact_p999) / exact_p999)
        for name in ("t-Digest", "Reservoir"):
            q_rows.append({
                "task": "tail_quantile",
                "budget_kb": kb,
                "algorithm": name,
                "metric_name": "p999_rel_err",
                "mean": round(float(np.mean(errs[name])), 5),
                "sd": round(float(np.std(errs[name])), 5),
            })

    all_rows = freq_rows + hll_rows + q_rows
    with (OUT / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    (OUT / "metrics.json").write_text(json.dumps({"n_stream": n_stream, "n_seeds": n_seeds, "rows": all_rows}, indent=2), encoding="utf-8")

    # 3-panel plot with clamped zero floor annotation & theoretical HLL RSE
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.7), dpi=150)
    floor = 1e-4
    for name, color, marker in [("CMS", "#64748b", "o"), ("CMS-CU", "#2563eb", "s"), ("SpaceSaving", "#16a34a", "^")]:
        ys = [max(r["mean"], floor) for r in freq_rows if r["algorithm"] == name]
        axes[0].plot(budgets_kb, ys, marker=marker, lw=2, color=color, label=name)
    axes[0].axhline(floor, color="#94a3b8", ls=":", lw=1.0, label="Exact-0 floor (1e-4)")
    axes[0].set_title("Zipf(1.15) Top-50 Freq Error (5 Seeds)")
    axes[0].set_xlabel("Total Memory Budget (KB)")
    axes[0].set_ylabel("Mean Relative Error (Log Scale)")
    axes[0].set_yscale("log")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend(fontsize=8)

    hll_x = np.arange(len(hll_rows))
    hll_y = [r["mean"] * 100 for r in hll_rows]
    hll_sd = [r["sd"] * 100 for r in hll_rows]
    theory = [104.0 / math.sqrt(1 << p) for p in [6, 8, 10, 12]]
    axes[1].bar(hll_x, hll_y, yerr=hll_sd, capsize=4, color="#7c3aed", alpha=0.82, label="Empirical HLL (±1 SD)")
    axes[1].plot(hll_x, theory, "ko--", lw=1.6, label="Theory 1.04/√m")
    axes[1].set_xticks(hll_x)
    axes[1].set_xticklabels([r["algorithm"] for r in hll_rows])
    axes[1].set_title("HyperLogLog Cardinality Error (5 Seeds)")
    axes[1].set_ylabel("Relative Error (%)")
    axes[1].grid(True, axis="y", alpha=0.3)
    axes[1].legend(fontsize=8)

    for name, color, marker in [("t-Digest", "#059669", "s"), ("Reservoir", "#ea580c", "o")]:
        ys = [r["mean"] * 100 for r in q_rows if r["algorithm"] == name]
        sds = [r["sd"] * 100 for r in q_rows if r["algorithm"] == name]
        axes[2].errorbar(budgets_kb, ys, yerr=sds, marker=marker, capsize=4, lw=2, color=color, label=f"{name} (±1 SD)")
    axes[2].set_title("Pareto p99.9 Error (Budgeted Buffer)")
    axes[2].set_xlabel("Total Memory Budget (KB)")
    axes[2].set_ylabel("Relative Error (%)")
    axes[2].grid(True, alpha=0.3)
    axes[2].legend(fontsize=8)

    fig.suptitle("Streaming Sketches V2: Strictly Matched Total Memory & 5-Seed Error Bars", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT / "stream_sketches_bench.png")
    plt.close(fig)
    print("P01 V2 benchmark complete.")


if __name__ == "__main__":
    run()
