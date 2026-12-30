#!/usr/bin/env python3
"""Exploratory R&D Lab (P11): Equal-Memory Streaming Heavy-Hitters & Frequency Estimation —
Count-Min Sketch (Standard) vs Count-Min Conservative Update (CM-CU) vs Count Sketch vs Space-Saving.

Preregistered Hypotheses:
- H1 (Zipfian Heavy-Hitter Accuracy, s=1.2, N=50,000, U=10,000, ~4 KB budget): On top-50 heavy hitters,
  Count-Min Conservative Update (CM-CU) cuts mean relative error by >= 40% vs standard Count-Min, while
  Space-Saving (k=256 tracked entries) achieves <= 2.0% top-50 mean relative error.
- H2 (Uniform-Stream Bias Regime, N=50,000, U=10,000, ~4 KB budget): Under uniform streams (no skew),
  Count Sketch maintains near-zero signed bias (|mean_signed_bias| <= 5.0 counts/item), whereas standard
  Count-Min exhibits systematic positive overestimation bias >= 30.0 counts/item.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def _hash_params(d: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    a = rng.integers(1, (1 << 31) - 1, size=d, dtype=np.uint64)
    b = rng.integers(0, (1 << 31) - 1, size=d, dtype=np.uint64)
    sa = rng.integers(1, (1 << 31) - 1, size=d, dtype=np.uint64)
    sb = rng.integers(0, (1 << 31) - 1, size=d, dtype=np.uint64)
    return a, b, sa, sb


def run_sketches(stream: np.ndarray, queries: np.ndarray, rng: np.random.Generator) -> dict[str, np.ndarray]:
    """Equal ~4 KB counter budget: d=4 x w=256 int32 counters (exact 4,096 B) for CM/CM-CU/CS; k=256 entries for Space-Saving."""
    d, w = 4, 256
    P = np.uint64((1 << 31) - 1)
    a, b, sa, sb = _hash_params(d, rng)

    # Exact int32 arrays: 4 * 256 * 4 bytes = 4,096 bytes each
    cm = np.zeros((d, w), dtype=np.int32)
    cmcu = np.zeros((d, w), dtype=np.int32)
    cs = np.zeros((d, w), dtype=np.int32)

    s_u64 = stream.astype(np.uint64)[:, None]
    cols = ((s_u64 * a[None, :] + b[None, :]) % P) % np.uint64(w)
    signs = np.where((((s_u64 * sa[None, :] + sb[None, :]) % P) & np.uint64(1)) == 0, np.int32(1), np.int32(-1))

    # Standard Count-Min & Count Sketch vectorized accumulation
    for r in range(d):
        np.add.at(cm[r], cols[:, r], np.int32(1))
        np.add.at(cs[r], cols[:, r], signs[:, r])

    # Count-Min Conservative Update (sequential by definition)
    cols_list = cols.tolist()
    for row_cols in cols_list:
        vals = [int(cmcu[r, row_cols[r]]) for r in range(d)]
        mn = min(vals)
        target = mn + 1
        for r in range(d):
            if cmcu[r, row_cols[r]] < target:
                cmcu[r, row_cols[r]] = target

    # Space-Saving (k = 256 tracked heavy hitters; ~4 KB key+count+pointer structure in C)
    k_cap = 256
    ss_counts: dict[int, int] = {}
    for x in stream.tolist():
        if x in ss_counts:
            ss_counts[x] += 1
        elif len(ss_counts) < k_cap:
            ss_counts[x] = 1
        else:
            min_key = min(ss_counts, key=ss_counts.__getitem__)
            min_val = ss_counts.pop(min_key)
            ss_counts[x] = min_val + 1
    ss_min_est = min(ss_counts.values()) if ss_counts else 0

    q_u64 = queries.astype(np.uint64)[:, None]
    q_cols = ((q_u64 * a[None, :] + b[None, :]) % P) % np.uint64(w)
    q_signs = np.where((((q_u64 * sa[None, :] + sb[None, :]) % P) & np.uint64(1)) == 0, 1, -1)

    est_cm = np.min([cm[r, q_cols[:, r]] for r in range(d)], axis=0)
    est_cmcu = np.min([cmcu[r, q_cols[:, r]] for r in range(d)], axis=0)
    cs_vals = np.array([cs[r, q_cols[:, r]].astype(np.float64) * q_signs[:, r] for r in range(d)], dtype=np.float64)
    est_cs = np.median(cs_vals, axis=0)
    est_ss = np.array([ss_counts.get(int(q), ss_min_est) for q in queries], dtype=np.float64)
    return {"CM_Std": est_cm.astype(np.float64), "CM_CU": est_cmcu.astype(np.float64), "CountSketch": est_cs, "SpaceSaving": est_ss}


def run_experiment(n_seeds: int = 12) -> dict:
    N, U = 50000, 10000
    methods = ["CM_Std", "CM_CU", "CountSketch", "SpaceSaving"]
    zipf_rel = {m: [] for m in methods}
    unif_bias = {m: [] for m in methods}
    unif_mae = {m: [] for m in methods}

    ranks = np.arange(1, U + 1, dtype=np.float64)
    zipf_p = 1.0 / (ranks ** 1.2)
    zipf_p /= zipf_p.sum()

    for seed in range(n_seeds):
        rng = np.random.default_rng(151100 + seed)
        # 1. Zipfian s=1.2 stream
        z_stream = rng.choice(U, size=N, p=zipf_p)
        z_true = Counter(z_stream.tolist())
        top50 = np.array([k for k, _ in z_true.most_common(50)], dtype=np.int64)
        top50_true = np.array([z_true[int(k)] for k in top50], dtype=np.float64)
        z_ests = run_sketches(z_stream, top50, rng)
        for m in methods:
            rel_err = np.mean(np.abs(z_ests[m] - top50_true) / top50_true) * 100.0
            zipf_rel[m].append(float(rel_err))

        # 2. Uniform stream (sample 500 query items)
        u_stream = rng.integers(0, U, size=N)
        u_true = Counter(u_stream.tolist())
        q_items = np.arange(0, 500, dtype=np.int64)
        q_true = np.array([u_true.get(int(k), 0) for k in q_items], dtype=np.float64)
        u_ests = run_sketches(u_stream, q_items, rng)
        for m in methods:
            diff = u_ests[m] - q_true
            unif_bias[m].append(float(np.mean(diff)))
            unif_mae[m].append(float(np.mean(np.abs(diff))))

    summary: dict = {
        "config": {
            "n_seeds": n_seeds,
            "N": N,
            "U": U,
            "sketch_counter_dtype": "int32",
            "sketch_counter_bytes": 4096,
            "spacesaving_k": 256,
            "memory_parity_note": "CM/CM-CU/CS use exact 4,096 B int32 arrays (4x256x4B); Space-Saving k=256 tracks keys+counts (~4 KB in compact C struct, higher overhead in Python dict).",
        },
        "zipf_top50": {},
        "uniform": {},
    }
    for m in methods:
        summary["zipf_top50"][m] = {
            "mean_rel_err_pct": round(float(np.mean(zipf_rel[m])), 2),
            "std_rel_err_pct": round(float(np.std(zipf_rel[m], ddof=1)), 2),
        }
        summary["uniform"][m] = {
            "mean_signed_bias": round(float(np.mean(unif_bias[m])), 2),
            "std_signed_bias": round(float(np.std(unif_bias[m], ddof=1)), 2),
            "mean_abs_err": round(float(np.mean(unif_mae[m])), 2),
        }

    cm_z = summary["zipf_top50"]["CM_Std"]["mean_rel_err_pct"]
    cmcu_z = summary["zipf_top50"]["CM_CU"]["mean_rel_err_pct"]
    ss_z = summary["zipf_top50"]["SpaceSaving"]["mean_rel_err_pct"]
    summary["derived"] = {
        "h1_cmcu_err_cut_vs_cm_pct": round((1.0 - cmcu_z / max(1e-9, cm_z)) * 100.0, 2),
        "h1_spacesaving_top50_rel_err_pct": ss_z,
        "h2_countsketch_unif_signed_bias": summary["uniform"]["CountSketch"]["mean_signed_bias"],
        "h2_cm_std_unif_signed_bias": summary["uniform"]["CM_Std"]["mean_signed_bias"],
        "h2_spacesaving_unif_signed_bias": summary["uniform"]["SpaceSaving"]["mean_signed_bias"],
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    methods = [
        ("CM_Std", "#dc2626", "Count-Min\n(Standard)"),
        ("CM_CU", "#2563eb", "Count-Min\n(Cons. Upd.)"),
        ("CountSketch", "#f59e0b", "Count\nSketch"),
        ("SpaceSaving", "#16a34a", "Space-Saving\n(k=256)"),
    ]
    z_vals = [summary["zipf_top50"][m]["mean_rel_err_pct"] for m, _, _ in methods]
    z_stds = [summary["zipf_top50"][m]["std_rel_err_pct"] for m, _, _ in methods]
    b1 = ax1.bar([l for _, _, l in methods], z_vals, yerr=z_stds, capsize=3, color=[c for _, c, _ in methods])
    mx1 = max(v + s for v, s in zip(z_vals, z_stds))
    for bar, v, s in zip(b1, z_vals, z_stds):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + s + mx1 * 0.03, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.4, fontweight="bold")
    ax1.set_ylim(0, mx1 * 1.25)
    ax1.set_ylabel("Top-50 Mean Relative Error (%)")
    ax1.set_title("Zipfian Stream (s = 1.2, Top-50 Heavy Hitters)", fontsize=10.2, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)

    u_vals = [summary["uniform"][m]["mean_signed_bias"] for m, _, _ in methods]
    u_stds = [summary["uniform"][m]["std_signed_bias"] for m, _, _ in methods]
    b2 = ax2.bar([l for _, _, l in methods], u_vals, yerr=u_stds, capsize=3, color=[c for _, c, _ in methods])
    mx2 = max(abs(v) + s for v, s in zip(u_vals, u_stds))
    for bar, v, s in zip(b2, u_vals, u_stds):
        y_pos = v + s + mx2 * 0.03 if v >= 0 else v - s - mx2 * 0.08
        ax2.text(bar.get_x() + bar.get_width() / 2, y_pos, f"{v:+.1f}", ha="center", va="bottom", fontsize=8.4, fontweight="bold")
    ax2.axhline(0, color="#0f172a", lw=1.0)
    ax2.set_ylim(-mx2 * 0.18, mx2 * 1.26)
    ax2.set_ylabel("Mean Signed Estimation Bias (counts/item)")
    ax2.set_title("Uniform Stream Overestimation Bias (4 KB int32)", fontsize=10.2, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)

    fig.suptitle("Streaming Heavy-Hitters Sketches at Equal 4 KB Counter Budget (12 Seeds)", fontsize=10.6, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(42)
    stream = np.array([1] * 500 + [2] * 200 + list(range(10, 310)), dtype=np.int64)
    ests = run_sketches(stream, np.array([1, 2], dtype=np.int64), rng)
    assert ests["CM_Std"][0] >= 500 and ests["CM_CU"][0] >= 500 and abs(ests["SpaceSaving"][0] - 500) <= 5
    print(f"heavy_hitters_lab self-test: PASS (true=500, CM={ests['CM_Std'][0]:.0f}, CMCU={ests['CM_CU'][0]:.0f}, SS={ests['SpaceSaving'][0]:.0f})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
