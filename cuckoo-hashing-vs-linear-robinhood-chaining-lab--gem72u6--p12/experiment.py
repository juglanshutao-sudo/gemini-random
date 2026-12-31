#!/usr/bin/env python3
"""Batch 72 P12 Exploratory R&D: Cuckoo Hashing vs Linear Probing, Robin Hood & Chaining.
12-seed reproducible benchmark across load factors alpha in {0.40, 0.75, 0.90}.
Scope note: 2-table Cuckoo hashing is evaluated without dynamic rehashing to expose
its theoretical alpha ≈ 0.50 phase transition; hit-lookup probes are measured strictly
on keys resident in the tables after insertion, while insertion failure rate is reported separately.
"""
from __future__ import annotations
import json
import math
import random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [20267221 + i for i in range(12)]
T_CRIT_DF11 = 2.201
CAP = 2048
ALPHAS = [0.40, 0.75, 0.90]
LOOKUP_N = 1000


def h1(k: int, s1: int, mod: int) -> int:
    return ((k * 2654435761 + s1) ^ (k >> 13)) % mod


def h2(k: int, s2: int, mod: int) -> int:
    return ((k * 2246822519 + s2) ^ (k >> 16)) % mod


def bench_cuckoo(keys: list[int], queries: list[int], seed: int) -> dict:
    half = CAP // 2
    t1 = [None] * half
    t2 = [None] * half
    s1 = seed * 1009 + 17
    s2 = seed * 2027 + 31
    failed = 0
    for k in keys:
        cur = k
        placed = False
        for _ in range(128):
            i1 = h1(cur, s1, half)
            if t1[i1] is None:
                t1[i1] = cur
                placed = True
                break
            cur, t1[i1] = t1[i1], cur
            i2 = h2(cur, s2, half)
            if t2[i2] is None:
                t2[i2] = cur
                placed = True
                break
            cur, t2[i2] = t2[i2], cur
        if not placed:
            failed += 1
    # Measure hit probes strictly on keys actually resident in t1/t2 (separate from fail_rate)
    resident_keys = [x for x in t1 if x is not None] + [x for x in t2 if x is not None]
    resident_set = set(resident_keys)
    q_rng = random.Random(seed * 9973 + len(resident_keys))
    valid_queries = [q for q in queries if q in resident_set]
    while len(valid_queries) < LOOKUP_N and resident_keys:
        valid_queries.append(q_rng.choice(resident_keys))
    probes = []
    for q in valid_queries[:LOOKUP_N]:
        if t1[h1(q, s1, half)] == q:
            probes.append(1)
        elif t2[h2(q, s2, half)] == q:
            probes.append(2)
        else:
            raise AssertionError(f"Resident key {q} not found in Cuckoo tables")
    return {
        "mean_probes": sum(probes) / len(probes),
        "max_probes": max(probes),
        "fail_rate": failed / len(keys),
    }


def bench_linear(keys: list[int], queries: list[int], seed: int) -> dict:
    tab = [None] * CAP
    s1 = seed * 1009 + 17
    for k in keys:
        idx = h1(k, s1, CAP)
        while tab[idx] is not None:
            idx = (idx + 1) % CAP
        tab[idx] = k
    probes = []
    for q in queries:
        idx = h1(q, s1, CAP)
        p = 1
        while tab[idx] is not None and tab[idx] != q:
            idx = (idx + 1) % CAP
            p += 1
        assert tab[idx] == q
        probes.append(p)
    return {"mean_probes": sum(probes) / len(probes), "max_probes": max(probes), "fail_rate": 0.0}


def bench_robin_hood(keys: list[int], queries: list[int], seed: int) -> dict:
    tab = [None] * CAP
    dists = [-1] * CAP
    s1 = seed * 1009 + 17
    for k in keys:
        idx = h1(k, s1, CAP)
        d = 0
        cur = k
        while True:
            if tab[idx] is None:
                tab[idx] = cur
                dists[idx] = d
                break
            if dists[idx] < d:
                tab[idx], cur = cur, tab[idx]
                dists[idx], d = d, dists[idx]
            idx = (idx + 1) % CAP
            d += 1
    probes = []
    for q in queries:
        idx = h1(q, s1, CAP)
        p = 1
        while tab[idx] is not None and tab[idx] != q:
            idx = (idx + 1) % CAP
            p += 1
        assert tab[idx] == q
        probes.append(p)
    return {"mean_probes": sum(probes) / len(probes), "max_probes": max(probes), "fail_rate": 0.0}


def bench_chaining(keys: list[int], queries: list[int], seed: int) -> dict:
    buckets: list[list[int]] = [[] for _ in range(CAP)]
    s1 = seed * 1009 + 17
    for k in keys:
        buckets[h1(k, s1, CAP)].append(k)
    probes = []
    for q in queries:
        b = buckets[h1(q, s1, CAP)]
        p = 0
        for item in b:
            p += 1
            if item == q:
                break
        probes.append(p)
    return {"mean_probes": sum(probes) / len(probes), "max_probes": max(probes), "fail_rate": 0.0}


def std_sample(xs: list[float]) -> float:
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def paired_t(a: list[float], b: list[float]) -> dict:
    n = len(a)
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": round(mean_d, 6), "t_stat": 0.0, "significant": False, "deterministic": True}
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {"mean_diff": round(mean_d, 6), "t_stat": round(t_stat, 4), "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    algos = ["Cuckoo", "Linear", "RobinHood", "Chaining"]
    summary: dict[str, dict] = {}

    for alpha in ALPHAS:
        n_ins = int(CAP * alpha)
        label = f"alpha_{int(alpha * 100)}"
        data = {a: {"mean_probes": [], "max_probes": [], "fail_rate": []} for a in algos}
        for seed in SEEDS:
            rng = random.Random(seed + int(alpha * 1000))
            keys = rng.sample(range(1, 10_000_000), n_ins)
            queries = [rng.choice(keys) for _ in range(LOOKUP_N)]
            for name, fn in (
                ("Cuckoo", bench_cuckoo),
                ("Linear", bench_linear),
                ("RobinHood", bench_robin_hood),
                ("Chaining", bench_chaining),
            ):
                r = fn(keys, queries, seed)
                for k in ("mean_probes", "max_probes", "fail_rate"):
                    data[name][k].append(r[k])
        summary[label] = {
            "alpha": alpha,
            "n_keys": n_ins,
            "mean_probes": {a: round(sum(data[a]["mean_probes"]) / len(SEEDS), 4) for a in algos},
            "std_mean_probes": {a: round(std_sample(data[a]["mean_probes"]), 4) for a in algos},
            "max_probes": {a: round(sum(data[a]["max_probes"]) / len(SEEDS), 2) for a in algos},
            "std_max_probes": {a: round(std_sample(data[a]["max_probes"]), 2) for a in algos},
            "fail_rate": {a: round(sum(data[a]["fail_rate"]) / len(SEEDS), 4) for a in algos},
            "std_fail_rate": {a: round(std_sample(data[a]["fail_rate"]), 4) for a in algos},
            "tests_max_probes": {
                "Cuckoo_vs_Linear": paired_t(data["Cuckoo"]["max_probes"], data["Linear"]["max_probes"]),
                "Cuckoo_vs_RobinHood": paired_t(data["Cuckoo"]["max_probes"], data["RobinHood"]["max_probes"]),
                "Cuckoo_vs_Chaining": paired_t(data["Cuckoo"]["max_probes"], data["Chaining"]["max_probes"]),
            },
            "tests_mean_probes": {
                "RobinHood_vs_Linear": paired_t(data["RobinHood"]["mean_probes"], data["Linear"]["mean_probes"]),
            },
        }

    low_ok = (
        summary["alpha_40"]["fail_rate"]["Cuckoo"] == 0.0
        and summary["alpha_40"]["max_probes"]["Cuckoo"] <= 2.0
        and summary["alpha_40"]["tests_max_probes"]["Cuckoo_vs_Linear"]["significant"]
    )
    high_fails = summary["alpha_75"]["fail_rate"]["Cuckoo"] > 0.01 and summary["alpha_90"]["fail_rate"]["Cuckoo"] > 0.05
    verdict = "有条件成立" if (low_ok and high_fails) else "部分成立"
    verdict_en = {"有条件成立": "Conditional", "部分成立": "Partial", "成立": "Supported", "已否证": "Refuted"}[verdict]

    report = {
        "seeds": SEEDS,
        "capacity": CAP,
        "t_crit_df11": T_CRIT_DF11,
        "scope_note": "2-table Cuckoo hashing evaluated without dynamic rehash/stash; hit probes are measured strictly on resident keys while insertion fail_rate is reported separately.",
        "verdict": verdict,
        "regimes": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.9), dpi=160)
    x = list(range(len(ALPHAS)))
    w = 0.19
    colors = {"Cuckoo": "#0284c7", "Linear": "#ef4444", "RobinHood": "#10b981", "Chaining": "#f59e0b"}
    reg_keys = [f"alpha_{int(a * 100)}" for a in ALPHAS]
    max_y1 = 0.0
    for i, a in enumerate(algos):
        vals = [summary[rk]["max_probes"][a] for rk in reg_keys]
        errs = [summary[rk]["std_max_probes"][a] for rk in reg_keys]
        xs = [xi + (i - 1.5) * w for xi in x]
        bars = ax1.bar(xs, vals, width=w, yerr=errs, capsize=2.5, label=a, color=colors[a], alpha=0.92)
        for b, v, e in zip(bars, vals, errs):
            top = v + e
            if top > max_y1:
                max_y1 = top
            ax1.text(b.get_x() + b.get_width() / 2, top * 1.13, f"{v:.1f}", ha="center", va="bottom", fontsize=7.2)
    ax1.set_yscale("log")
    ax1.set_ylim(1.0, max_y1 * 2.8)
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"α={a:.2f}" for a in ALPHAS])
    ax1.set_ylabel("Mean Worst-Case Hit Probes (log scale)")
    ax1.set_title("Worst-Case Hit Probes (Resident Keys, 12 seeds)")
    ax1.grid(axis="y", which="both", linestyle="--", alpha=0.32)
    ax1.legend(loc="upper left", fontsize=8.2, ncol=2)

    fail_vals = [summary[rk]["fail_rate"]["Cuckoo"] * 100.0 for rk in reg_keys]
    fail_errs = [summary[rk]["std_fail_rate"]["Cuckoo"] * 100.0 for rk in reg_keys]
    bars2 = ax2.bar([f"α={a:.2f}" for a in ALPHAS], fail_vals, yerr=fail_errs, capsize=4, width=0.45, color="#0284c7", alpha=0.92)
    max_y2 = max(v + e for v, e in zip(fail_vals, fail_errs))
    for b, v, e in zip(bars2, fail_vals, fail_errs):
        ax2.text(b.get_x() + b.get_width() / 2, v + e + 0.6, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.5)
    ax2.set_ylabel("2-Table Cuckoo Insertion Failure Rate (%)")
    ax2.set_title("Cuckoo Phase Transition (No Rehash, Threshold α ≈ 0.50)")
    ax2.set_ylim(0, max_y2 + 4.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    fig.suptitle(f"Cuckoo Hashing vs Linear/RobinHood/Chaining (M={CAP}, 12 seeds) — Verdict: {verdict_en}", fontsize=11)
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)
    print(f"P12 PASS | verdict={verdict}")
    for rk in reg_keys:
        print(f"  {rk}: max_probes={summary[rk]['max_probes']}, cuckoo_fail={summary[rk]['fail_rate']['Cuckoo']}")


if __name__ == "__main__":
    main()
