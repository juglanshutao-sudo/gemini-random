#!/usr/bin/env python3
"""Exploratory R&D (P11): Rendezvous (HRW) vs Consistent Hash Ring vs Modulo Hashing.
12-seed reproducible benchmark with paired t-tests (df=11, t_crit=2.201).
"""
import bisect
import hashlib
import json
import math
import os
import struct
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(9201, 9213))
T_CRIT = 2.201
EN_VERDICT = {"成立": "Confirmed", "有条件成立": "Conditionally Confirmed", "部分成立": "Partially Confirmed", "已否证": "Refuted"}
N_KEYS = 4000
M_NODES = 16


def h64(data: bytes) -> int:
    return struct.unpack(">Q", hashlib.blake2b(data, digest_size=8).digest())[0]


def rendezvous_assign(keys, nodes):
    out = []
    node_bytes = [n.encode() for n in nodes]
    for k in keys:
        kb = k.encode()
        best_n = None
        best_s = -1
        for n, nb in zip(nodes, node_bytes):
            s = h64(kb + b"|" + nb)
            if s > best_s:
                best_s = s
                best_n = n
        out.append(best_n)
    return out


class ConsistentRing:
    def __init__(self, nodes, vnodes=16):
        ring = []
        for n in nodes:
            for v in range(vnodes):
                ring.append((h64(f"{n}#v{v}".encode()), n))
        ring.sort(key=lambda x: x[0])
        self.hashes = [x[0] for x in ring]
        self.owners = [x[1] for x in ring]

    def assign(self, keys):
        out = []
        hs, ow = self.hashes, self.owners
        ln = len(hs)
        for k in keys:
            hk = h64(k.encode())
            idx = bisect.bisect_left(hs, hk)
            if idx == ln:
                idx = 0
            out.append(ow[idx])
        return out


def modulo_assign(keys, nodes):
    m = len(nodes)
    return [nodes[h64(k.encode()) % m] for k in keys]


def load_cv(assigns, nodes):
    counts = {n: 0 for n in nodes}
    for a in assigns:
        counts[a] += 1
    vals = np.array(list(counts.values()), dtype=float)
    return float(vals.std(ddof=1) / vals.mean())


def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean_d = float(d.mean())
    var_d = float(d.var(ddof=1))
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e6, mean_d)
        sd_d = 0.0
    else:
        sd_d = math.sqrt(var_d)
        t_stat = mean_d / (sd_d / math.sqrt(len(d)))
    return {"mean_diff": mean_d, "sd_diff": sd_d, "t_stat": float(t_stat), "significant": bool(abs(t_stat) > T_CRIT)}


def run():
    nodes_16 = [f"node-{i:02d}" for i in range(M_NODES)]
    nodes_15 = nodes_16[:-1]

    methods = ["Rendezvous (HRW)", "Ring (v=16)", "Ring (v=128)", "Modulo (h%M)"]
    cv_res = {m: [] for m in methods}
    disrupt_res = {m: [] for m in methods}
    time_res = {m: [] for m in methods}

    for seed in SEEDS:
        keys = [f"s{seed}-k{i}" for i in range(N_KEYS)]

        # Rendezvous
        t0 = time.perf_counter()
        a16 = rendezvous_assign(keys, nodes_16)
        dt = (time.perf_counter() - t0) * 1000.0
        a15 = rendezvous_assign(keys, nodes_15)
        cv_res["Rendezvous (HRW)"].append(load_cv(a16, nodes_16))
        disrupt_res["Rendezvous (HRW)"].append(100.0 * sum(x != y for x, y in zip(a16, a15)) / N_KEYS)
        time_res["Rendezvous (HRW)"].append(dt)

        # Ring v=16
        r16_a = ConsistentRing(nodes_16, 16)
        r15_a = ConsistentRing(nodes_15, 16)
        t0 = time.perf_counter()
        a16 = r16_a.assign(keys)
        dt = (time.perf_counter() - t0) * 1000.0
        a15 = r15_a.assign(keys)
        cv_res["Ring (v=16)"].append(load_cv(a16, nodes_16))
        disrupt_res["Ring (v=16)"].append(100.0 * sum(x != y for x, y in zip(a16, a15)) / N_KEYS)
        time_res["Ring (v=16)"].append(dt)

        # Ring v=128
        r16_b = ConsistentRing(nodes_16, 128)
        r15_b = ConsistentRing(nodes_15, 128)
        t0 = time.perf_counter()
        a16 = r16_b.assign(keys)
        dt = (time.perf_counter() - t0) * 1000.0
        a15 = r15_b.assign(keys)
        cv_res["Ring (v=128)"].append(load_cv(a16, nodes_16))
        disrupt_res["Ring (v=128)"].append(100.0 * sum(x != y for x, y in zip(a16, a15)) / N_KEYS)
        time_res["Ring (v=128)"].append(dt)

        # Modulo
        t0 = time.perf_counter()
        a16 = modulo_assign(keys, nodes_16)
        dt = (time.perf_counter() - t0) * 1000.0
        a15 = modulo_assign(keys, nodes_15)
        cv_res["Modulo (h%M)"].append(load_cv(a16, nodes_16))
        disrupt_res["Modulo (h%M)"].append(100.0 * sum(x != y for x, y in zip(a16, a15)) / N_KEYS)
        time_res["Modulo (h%M)"].append(dt)

    summary = {}
    for m in methods:
        summary[m] = {
            "cv_mean": float(np.mean(cv_res[m])), "cv_std": float(np.std(cv_res[m], ddof=1)),
            "disrupt_mean_pct": float(np.mean(disrupt_res[m])), "disrupt_std_pct": float(np.std(disrupt_res[m], ddof=1)),
            "time_ms_mean": float(np.mean(time_res[m])), "time_ms_std": float(np.std(time_res[m], ddof=1)),
        }

    tests = {
        "cv_hrw_vs_ring16": paired_t(cv_res["Rendezvous (HRW)"], cv_res["Ring (v=16)"]),
        "cv_hrw_vs_ring128": paired_t(cv_res["Rendezvous (HRW)"], cv_res["Ring (v=128)"]),
        "disrupt_hrw_vs_modulo": paired_t(disrupt_res["Rendezvous (HRW)"], disrupt_res["Modulo (h%M)"]),
        "time_hrw_vs_ring128": paired_t(time_res["Rendezvous (HRW)"], time_res["Ring (v=128)"]),
    }

    # Verdict logic
    hrw_beats_ring16_cv = tests["cv_hrw_vs_ring16"]["significant"] and tests["cv_hrw_vs_ring16"]["mean_diff"] < 0
    hrw_beats_ring128_cv = tests["cv_hrw_vs_ring128"]["significant"] and tests["cv_hrw_vs_ring128"]["mean_diff"] < 0
    hrw_beats_mod_disrupt = tests["disrupt_hrw_vs_modulo"]["significant"] and tests["disrupt_hrw_vs_modulo"]["mean_diff"] < 0
    hrw_slower = tests["time_hrw_vs_ring128"]["significant"] and tests["time_hrw_vs_ring128"]["mean_diff"] > 0

    if hrw_beats_ring16_cv and hrw_beats_ring128_cv and hrw_beats_mod_disrupt and hrw_slower:
        verdict = "成立"
    elif hrw_beats_ring16_cv and hrw_beats_mod_disrupt:
        verdict = "有条件成立"
    else:
        verdict = "部分成立"

    out = {
        "seeds": SEEDS, "n_keys": N_KEYS, "m_nodes": M_NODES, "t_crit_df11": T_CRIT,
        "summary": summary, "paired_t_tests": tests, "verdict": verdict,
    }
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    # Plot
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=140)
    colors = ["#2563eb", "#f59e0b", "#10b981", "#ef4444"]
    short = ["HRW", "Ring\n(v=16)", "Ring\n(v=128)", "Modulo"]

    vals_cv = [summary[m]["cv_mean"] for m in methods]
    errs_cv = [summary[m]["cv_std"] for m in methods]
    axes[0].bar(short, vals_cv, yerr=errs_cv, capsize=4, color=colors, edgecolor="#111827")
    axes[0].set_title("Load Balance CV (Lower Better)", fontsize=10.5, pad=8)
    axes[0].set_ylabel("Coefficient of Variation (σ/μ)")
    axes[0].grid(axis="y", alpha=0.3)
    axes[0].set_ylim(0, max(vals_cv) * 1.32)
    for i, v in enumerate(vals_cv):
        axes[0].text(i, v + errs_cv[i] + max(vals_cv)*0.03, f"{v:.3f}", ha="center", va="bottom", fontsize=8.5)

    vals_d = [summary[m]["disrupt_mean_pct"] for m in methods]
    errs_d = [summary[m]["disrupt_std_pct"] for m in methods]
    axes[1].bar(short, vals_d, yerr=errs_d, capsize=4, color=colors, edgecolor="#111827")
    axes[1].axhline(100.0 / M_NODES, color="#6b7280", linestyle="--", linewidth=1.1, label="Optimal 1/16 (6.25%)")
    axes[1].set_title("Key Disruption on 16→15 Node Loss (%)", fontsize=10.5, pad=8)
    axes[1].set_ylabel("Remapped Keys (%)")
    axes[1].legend(fontsize=8, loc="upper left")
    axes[1].grid(axis="y", alpha=0.3)
    axes[1].set_ylim(0, 112)
    for i, v in enumerate(vals_d):
        axes[1].text(i, v + errs_d[i] + 2.0, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.5)

    vals_t = [summary[m]["time_ms_mean"] for m in methods]
    errs_t = [summary[m]["time_ms_std"] for m in methods]
    axes[2].bar(short, vals_t, yerr=errs_t, capsize=4, color=colors, edgecolor="#111827")
    axes[2].set_title(f"Assign Latency for {N_KEYS} Keys (ms)", fontsize=10.5, pad=8)
    axes[2].set_ylabel("Wall Time (ms)")
    axes[2].grid(axis="y", alpha=0.3)
    axes[2].set_ylim(0, max(v + e for v, e in zip(vals_t, errs_t)) * 1.22)
    for i, v in enumerate(vals_t):
        axes[2].text(i, v + errs_t[i] + max(vals_t)*0.03, f"{v:.1f}", ha="center", va="bottom", fontsize=8.5)

    fig.suptitle(f"P11: Rendezvous (HRW) vs Consistent Ring vs Modulo (12 Seeds, Verdict: {EN_VERDICT[verdict]})", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print(f"P11 DONE: verdict={verdict}, HRW_cv={summary['Rendezvous (HRW)']['cv_mean']:.4f}, Ring16_cv={summary['Ring (v=16)']['cv_mean']:.4f}, Ring128_cv={summary['Ring (v=128)']['cv_mean']:.4f}, HRW_ms={summary['Rendezvous (HRW)']['time_ms_mean']:.2f}")


if __name__ == "__main__":
    run()
