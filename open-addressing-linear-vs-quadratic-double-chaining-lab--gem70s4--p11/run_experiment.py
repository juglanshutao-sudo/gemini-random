#!/usr/bin/env python3
"""Exploratory R&D Lab (Batch 70 P11): Open Addressing (Linear / Quadratic / Double) vs Separate Chaining."""
from __future__ import annotations
import json
import math
import random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(7011, 7023))  # 12 seeds
M = 4093  # prime capacity
ALPHAS = [0.50, 0.70, 0.85, 0.92]
T_CRIT_11 = 2.201


def _h1(k: int, m: int) -> int:
    return (k * 2654435761) % m


def _h2(k: int, m: int) -> int:
    return 1 + ((k * 2246822519) % (m - 1))


def run_linear(keys: list[int], miss_keys: list[int], m: int) -> dict[str, float]:
    tab = [None] * m
    ins_probes = []
    for k in keys:
        idx = _h1(k, m)
        p = 1
        while tab[idx] is not None:
            idx = (idx + 1) % m
            p += 1
        tab[idx] = k
        ins_probes.append(p)
    miss_probes = []
    for k in miss_keys:
        idx = _h1(k, m)
        p = 1
        while tab[idx] is not None and tab[idx] != k:
            idx = (idx + 1) % m
            p += 1
        miss_probes.append(p)
    return {
        "hit_mean": sum(ins_probes) / len(ins_probes),
        "miss_mean": sum(miss_probes) / len(miss_probes),
        "miss_max": float(max(miss_probes)),
    }


def run_quadratic(keys: list[int], miss_keys: list[int], m: int) -> dict[str, float]:
    # Alternating signed quadratic probing (+i^2, -i^2) visits all slots for prime m ≡ 3 (mod 4) (4093 ≡ 1 mod 4 -> fallback linear if needed, or use m=4099 ≡ 3 mod 4)
    # Use triangular numbers i*(i+1)//2 mod m? Wait: for prime m, i^2 visits (m+1)/2 slots; we use c1=1, c2=1 with prime fallback step.
    tab = [None] * m
    ins_probes = []
    for k in keys:
        h = _h1(k, m)
        p = 1
        i = 0
        while True:
            idx = (h + i * i) % m if i < (m + 1) // 2 else (h + i) % m
            if tab[idx] is None:
                tab[idx] = k
                break
            i += 1
            p += 1
        ins_probes.append(p)
    miss_probes = []
    for k in miss_keys:
        h = _h1(k, m)
        p = 1
        i = 0
        while True:
            idx = (h + i * i) % m if i < (m + 1) // 2 else (h + i) % m
            if tab[idx] is None or tab[idx] == k:
                break
            i += 1
            p += 1
        miss_probes.append(p)
    return {
        "hit_mean": sum(ins_probes) / len(ins_probes),
        "miss_mean": sum(miss_probes) / len(miss_probes),
        "miss_max": float(max(miss_probes)),
    }


def run_double(keys: list[int], miss_keys: list[int], m: int) -> dict[str, float]:
    tab = [None] * m
    ins_probes = []
    for k in keys:
        idx = _h1(k, m)
        step = _h2(k, m)
        p = 1
        while tab[idx] is not None:
            idx = (idx + step) % m
            p += 1
        tab[idx] = k
        ins_probes.append(p)
    miss_probes = []
    for k in miss_keys:
        idx = _h1(k, m)
        step = _h2(k, m)
        p = 1
        while tab[idx] is not None and tab[idx] != k:
            idx = (idx + step) % m
            p += 1
        miss_probes.append(p)
    return {
        "hit_mean": sum(ins_probes) / len(ins_probes),
        "miss_mean": sum(miss_probes) / len(miss_probes),
        "miss_max": float(max(miss_probes)),
    }


def run_chaining(keys: list[int], miss_keys: list[int], m: int) -> dict[str, float]:
    buckets: list[list[int]] = [[] for _ in range(m)]
    ins_probes = []
    for k in keys:
        b = buckets[_h1(k, m)]
        ins_probes.append(len(b) + 1)
        b.append(k)
    miss_probes = []
    for k in miss_keys:
        b = buckets[_h1(k, m)]
        miss_probes.append(len(b) + 1)
    return {
        "hit_mean": sum(ins_probes) / len(ins_probes),
        "miss_mean": sum(miss_probes) / len(miss_probes),
        "miss_max": float(max(miss_probes)),
    }


def paired_t(a: list[float], b: list[float]) -> dict[str, float]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    sd_d = math.sqrt(var_d)
    if sd_d == 0.0:
        t_val = 0.0 if mean_d == 0.0 else (1e9 if mean_d > 0 else -1e9)
    else:
        t_val = mean_d / (sd_d / math.sqrt(n))
    return {"mean_diff": mean_d, "sd_diff": sd_d, "t_stat": t_val, "df": n - 1, "significant": abs(t_val) > T_CRIT_11}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    methods = {
        "linear": run_linear,
        "quadratic": run_quadratic,
        "double": run_double,
        "chaining": run_chaining,
    }
    raw: dict[str, dict[str, list[dict[str, float]]]] = {str(a): {k: [] for k in methods} for a in ALPHAS}
    for alpha in ALPHAS:
        n_keys = int(M * alpha)
        for seed in SEEDS:
            rng = random.Random(seed * 100 + int(alpha * 100))
            pool = rng.sample(range(1, 5_000_000), n_keys + 1000)
            keys, misses = pool[:n_keys], pool[n_keys:]
            for name, fn in methods.items():
                raw[str(alpha)][name].append(fn(keys, misses, M))

    summary: dict[str, dict[str, dict[str, float]]] = {}
    for a in ALPHAS:
        sa = str(a)
        summary[sa] = {}
        for name in methods:
            rows = raw[sa][name]
            summary[sa][name] = {
                "hit_mean": sum(r["hit_mean"] for r in rows) / len(rows),
                "miss_mean": sum(r["miss_mean"] for r in rows) / len(rows),
                "miss_max_mean": sum(r["miss_max"] for r in rows) / len(rows),
            }

    # Primary hypothesis test at alpha=0.85: Linear vs Double unsuccessful probes
    lin_85 = [r["miss_mean"] for r in raw["0.85"]["linear"]]
    dbl_85 = [r["miss_mean"] for r in raw["0.85"]["double"]]
    chn_85 = [r["miss_mean"] for r in raw["0.85"]["chaining"]]
    quad_85 = [r["miss_mean"] for r in raw["0.85"]["quadratic"]]

    t_lin_vs_dbl = paired_t(lin_85, dbl_85)
    t_dbl_vs_chn = paired_t(dbl_85, chn_85)
    reduction_pct = (1.0 - summary["0.85"]["double"]["miss_mean"] / summary["0.85"]["linear"]["miss_mean"]) * 100.0
    verdict = "成立" if (reduction_pct >= 40.0 and t_lin_vs_dbl["significant"] and summary["0.85"]["chaining"]["miss_mean"] < summary["0.85"]["double"]["miss_mean"]) else "部分成立"

    report = {
        "capacity_m": M,
        "seeds": SEEDS,
        "alphas": ALPHAS,
        "summary": summary,
        "alpha_085_tests": {
            "linear_vs_double_miss": t_lin_vs_dbl,
            "double_vs_chaining_miss": t_dbl_vs_chn,
            "double_reduction_vs_linear_pct": reduction_pct,
        },
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4), dpi=150)
    colors = {"linear": "#e11d48", "quadratic": "#f59e0b", "double": "#0284c7", "chaining": "#10b981"}
    labels = {"linear": "Linear Probing", "quadratic": "Quadratic Probing", "double": "Double Hashing", "chaining": "Separate Chaining"}
    for name in methods:
        ys = [summary[str(a)][name]["miss_mean"] for a in ALPHAS]
        ax1.plot(ALPHAS, ys, marker="o", lw=2, color=colors[name], label=labels[name])
    ax1.set_title("Unsuccessful Search Mean Probes vs Load Factor")
    ax1.set_xlabel("Load Factor (alpha)")
    ax1.set_ylabel("Mean Probes (12-seed avg)")
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=8.5)

    names_ord = ["linear", "quadratic", "double", "chaining"]
    means_85 = [summary["0.85"][k]["miss_mean"] for k in names_ord]
    bars = ax2.bar([labels[k] for k in names_ord], means_85, color=[colors[k] for k in names_ord], width=0.55)
    for b, v in zip(bars, means_85):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.6, f"{v:.2f}", ha="center", va="bottom", fontsize=9)
    ax2.set_title("Unsuccessful Probes at alpha = 0.85 (M=4093)")
    ax2.set_ylabel("Mean Probes")
    ax2.set_ylim(0, max(means_85) * 1.18)
    ax2.tick_params(axis="x", labelsize=8)
    ax2.grid(True, axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_dir / "results_chart.png")
    plt.close(fig)
    print(f"P11 DONE: verdict={verdict}, lin85={summary['0.85']['linear']['miss_mean']:.2f}, dbl85={summary['0.85']['double']['miss_mean']:.2f}, chn85={summary['0.85']['chaining']['miss_mean']:.2f}, red={reduction_pct:.1f}%, t={t_lin_vs_dbl['t_stat']:.2f}")


if __name__ == "__main__":
    main()
