#!/usr/bin/env python3
"""Exploratory R&D Lab P13: Hash Table Collision Resolution Benchmark.

Compares Quadratic Probing (triangular step i*(i+1)/2 mod M) vs Linear Probing,
Double Hashing, and Separate Chaining across load factors alpha in {0.50, 0.75, 0.90}
and 12 seeds (M=4096 capacity).
"""
from __future__ import annotations

import json
import math
import random
import statistics
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(761301, 761313))  # 12 seeds
M = 4096
MASK = M - 1
ALPHAS = [0.50, 0.75, 0.90]
Q_LOOKUPS = 4000
T_CRIT_DF11 = 2.201


def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
        return {
            "mean_diff": mean_d,
            "sd_diff": 0.0,
            "t_stat": t_stat,
            "df": n - 1,
            "significant_05": abs(mean_d) > 1e-18,
            "deterministic": True,
        }
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {
        "mean_diff": mean_d,
        "sd_diff": math.sqrt(var_d),
        "t_stat": t_stat,
        "df": n - 1,
        "significant_05": abs(t_stat) > T_CRIT_DF11,
        "deterministic": False,
    }


def mix64(x: int) -> int:
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return x ^ (x >> 31)


def h1(k: int) -> int:
    return mix64(k) & MASK


def h2(k: int) -> int:
    # Always odd -> coprime to power-of-2 M=4096
    return ((mix64(k ^ 0x9E3779B97F4A7C15) & (M - 1)) | 1)


def eval_open_addressing(keys: List[int], queries: List[int], mode: str) -> Tuple[float, float]:
    table = [None] * M
    ins_probes = 0
    for k in keys:
        base = h1(k)
        step = h2(k) if mode == "double" else 1
        for i in range(M):
            ins_probes += 1
            if mode == "linear":
                idx = (base + i) & MASK
            elif mode == "quadratic":
                idx = (base + ((i * (i + 1)) >> 1)) & MASK
            else:
                idx = (base + i * step) & MASK
            if table[idx] is None:
                table[idx] = k
                break
    qry_probes = 0
    for q in queries:
        base = h1(q)
        step = h2(q) if mode == "double" else 1
        for i in range(M):
            qry_probes += 1
            if mode == "linear":
                idx = (base + i) & MASK
            elif mode == "quadratic":
                idx = (base + ((i * (i + 1)) >> 1)) & MASK
            else:
                idx = (base + i * step) & MASK
            slot = table[idx]
            if slot is None or slot == q:
                break
    return ins_probes / len(keys), qry_probes / len(queries)


def eval_chaining(keys: List[int], queries: List[int]) -> Tuple[float, float]:
    buckets: List[List[int]] = [[] for _ in range(M)]
    ins_probes = 0
    for k in keys:
        b = buckets[h1(k)]
        ins_probes += 1 + len(b)
        b.append(k)
    qry_probes = 0
    for q in queries:
        b = buckets[h1(q)]
        if not b:
            qry_probes += 1
        else:
            found = False
            for item in b:
                qry_probes += 1
                if item == q:
                    found = True
                    break
    return ins_probes / len(keys), qry_probes / len(queries)


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    methods = ["linear", "quadratic", "double", "chaining"]
    agg_qry: Dict[float, Dict[str, List[float]]] = {a: {m: [] for m in methods} for a in ALPHAS}
    agg_ins: Dict[float, Dict[str, List[float]]] = {a: {m: [] for m in methods} for a in ALPHAS}

    for alpha in ALPHAS:
        n_keys = int(M * alpha)
        for seed in SEEDS:
            rng = random.Random(seed + int(alpha * 1000))
            keys = rng.sample(range(1, 10_000_000), n_keys)
            # 50% hit queries, 50% miss queries
            hits = [keys[rng.randrange(n_keys)] for _ in range(Q_LOOKUPS // 2)]
            misses = [rng.randrange(20_000_000, 30_000_000) for _ in range(Q_LOOKUPS // 2)]
            queries = hits + misses

            for mode in ("linear", "quadratic", "double"):
                ip, qp = eval_open_addressing(keys, queries, mode)
                agg_ins[alpha][mode].append(ip)
                agg_qry[alpha][mode].append(qp)
            ip, qp = eval_chaining(keys, queries)
            agg_ins[alpha]["chaining"].append(ip)
            agg_qry[alpha]["chaining"].append(qp)

    # Primary comparison at alpha=0.90
    lin90 = agg_qry[0.90]["linear"]
    quad90 = agg_qry[0.90]["quadratic"]
    dbl90 = agg_qry[0.90]["double"]
    chn90 = agg_qry[0.90]["chaining"]

    m_lin90 = statistics.mean(lin90)
    m_quad90 = statistics.mean(quad90)
    m_dbl90 = statistics.mean(dbl90)
    m_chn90 = statistics.mean(chn90)

    quad_reduction_pct = (m_lin90 - m_quad90) / m_lin90 * 100.0
    t_lin_vs_quad = paired_t_df11(lin90, quad90)
    t_quad_vs_dbl = paired_t_df11(quad90, dbl90)

    if quad_reduction_pct >= 25.0 and t_lin_vs_quad["significant_05"] and m_dbl90 < m_quad90 and m_chn90 <= 2.0:
        verdict = "成立"
        verdict_note = (
            f"At alpha=0.90, Quadratic Probing cut mean lookup probes by {quad_reduction_pct:.1f}% vs Linear Probing "
            f"({m_quad90:.2f} vs {m_lin90:.2f}, t={t_lin_vs_quad['t_stat']:.2f}, df=11); Double Hashing further improved to "
            f"{m_dbl90:.2f} (t={t_quad_vs_dbl['t_stat']:.2f}), and Chaining averaged {m_chn90:.2f}."
        )
    elif quad_reduction_pct > 0 and t_lin_vs_quad["significant_05"]:
        verdict = "部分成立"
        verdict_note = f"Quadratic Probing reduced probes by {quad_reduction_pct:.1f}% vs Linear (t={t_lin_vs_quad['t_stat']:.2f})."
    else:
        verdict = "已否证"
        verdict_note = f"Quadratic Probing did not achieve expected probe reduction ({quad_reduction_pct:+.1f}%)."

    summary = {
        "experiment": "P13 Hash Table Collision Resolution (M=4096, alpha=0.50/0.75/0.90, 12 seeds)",
        "verdict": verdict,
        "verdict_note": verdict_note,
        "by_load_factor": {
            str(a): {
                m: {
                    "lookup_probes_mean": round(statistics.mean(agg_qry[a][m]), 4),
                    "lookup_probes_sd": round(statistics.stdev(agg_qry[a][m]), 4),
                    "insert_probes_mean": round(statistics.mean(agg_ins[a][m]), 4),
                    "per_seed_lookup_probes": [round(x, 4) for x in agg_qry[a][m]],
                }
                for m in methods
            }
            for a in ALPHAS
        },
        "alpha_090_comparisons": {
            "quad_vs_linear_probe_reduction_pct": round(quad_reduction_pct, 2),
            "linear_minus_quadratic": t_lin_vs_quad,
            "quadratic_minus_double": t_quad_vs_dbl,
        },
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)

    # Subplot 1: Mean lookup probes vs load factor (line chart)
    colors = {"linear": "#dc2626", "quadratic": "#2563eb", "double": "#059669", "chaining": "#7c3aed"}
    labels_map = {"linear": "Linear Probing", "quadratic": "Quadratic Probing", "double": "Double Hashing", "chaining": "Separate Chaining"}
    for m in methods:
        ys = [statistics.mean(agg_qry[a][m]) for a in ALPHAS]
        es = [statistics.stdev(agg_qry[a][m]) for a in ALPHAS]
        ax1.errorbar(ALPHAS, ys, yerr=es, marker="o", capsize=4, linewidth=2.0, color=colors[m], label=labels_map[m])
    ax1.set_xticks(ALPHAS)
    ax1.set_xlabel("Load Factor α")
    ax1.set_ylabel("Mean Lookup Probes (50% Hit / 50% Miss)")
    ax1.set_title("Probe Scaling Across Load Factors (M=4096)")
    ax1.legend(fontsize=8.5, loc="upper left")
    ax1.grid(True, linestyle="--", alpha=0.35)

    # Subplot 2: Bar chart at alpha=0.90
    m_names = ["Linear\nProbing", "Quadratic\nProbing", "Double\nHashing", "Separate\nChaining"]
    m_vals = [m_lin90, m_quad90, m_dbl90, m_chn90]
    m_sds = [statistics.stdev(lin90), statistics.stdev(quad90), statistics.stdev(dbl90), statistics.stdev(chn90)]
    yerr_lo = [min(v, s) for v, s in zip(m_vals, m_sds)]
    bars = ax2.bar(m_names, m_vals, yerr=[yerr_lo, m_sds], capsize=5, color=[colors[m] for m in methods], edgecolor="#1e293b", linewidth=0.8)
    ymax2 = max(v + s for v, s in zip(m_vals, m_sds)) * 1.25
    ax2.set_ylim(0, ymax2)
    for b, v, s in zip(bars, m_vals, m_sds):
        ax2.text(b.get_x() + b.get_width() / 2, v + s + ymax2 * 0.03, f"{v:.2f}±{s:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax2.set_ylabel("Mean Lookup Probes at α = 0.90")
    ax2.set_title("High-Load Collision Comparison (α = 0.90)")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    verdict_en = {"成立": "SUPPORTED", "有条件成立": "CONDITIONAL", "部分成立": "PARTIAL", "已否证": "FALSIFIED"}.get(verdict, verdict)
    fig.suptitle(f"P13 Hash Collision Resolution (M=4096, 12 Seeds) — Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)

    print(f"P13 DONE | Verdict={verdict} | α=0.90: Lin={m_lin90:.2f}, Quad={m_quad90:.2f} (-{quad_reduction_pct:.1f}%, t={t_lin_vs_quad['t_stat']:.2f}), Dbl={m_dbl90:.2f}, Chn={m_chn90:.2f}")


if __name__ == "__main__":
    main()
