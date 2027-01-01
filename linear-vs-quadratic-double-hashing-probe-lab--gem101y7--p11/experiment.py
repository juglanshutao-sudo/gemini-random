#!/usr/bin/env python3
"""Batch 101 P11 (V3): Open-Addressing Hash Probing — Linear vs Quadratic vs Double Hashing (12-seed Lab)."""
import json, math, random, statistics, time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(10101, 10113))
M = 4096
LOADS = [0.50, 0.70, 0.85, 0.92]
N_MISSES = 2000
TIMING_REPS = 3
T_CRIT = 2.201  # df=11, two-sided alpha=0.05

def h1(k): return ((k * 2654435761) & 0xFFFFFFFF) % M
def h2(k): return (((k * 2246822519) & 0xFFFFFFFF) % (M // 2)) * 2 + 1  # always odd, coprime to 4096

def _probe_misses(scheme, table, misses, mask):
    miss_probes = 0
    for k in misses:
        idx0 = h1(k)
        step = h2(k) if scheme == "double" else 1
        i = 0
        while True:
            miss_probes += 1
            if scheme == "linear":
                pos = (idx0 + i) & mask
            elif scheme == "quadratic":
                pos = (idx0 + (i * (i + 1)) // 2) & mask
            else:
                pos = (idx0 + i * step) & mask
            v = table[pos]
            if v is None or v == k:
                break
            i += 1
    return miss_probes

def run_scheme(scheme, keys, misses):
    table = [None] * M
    mask = M - 1
    ins_probes = 0
    for k in keys:
        idx0 = h1(k)
        step = h2(k) if scheme == "double" else 1
        i = 0
        while True:
            ins_probes += 1
            if scheme == "linear":
                pos = (idx0 + i) & mask
            elif scheme == "quadratic":
                pos = (idx0 + (i * (i + 1)) // 2) & mask
            else:
                pos = (idx0 + i * step) & mask
            if table[pos] is None:
                table[pos] = k
                break
            i += 1
    # Warmup pass
    miss_probes = _probe_misses(scheme, table, misses, mask)
    times = []
    for _ in range(TIMING_REPS):
        t0 = time.perf_counter()
        _probe_misses(scheme, table, misses, mask)
        times.append((time.perf_counter() - t0) * 1000.0)
    return {
        "avg_ins_probes": ins_probes / len(keys),
        "avg_miss_probes": miss_probes / len(misses),
        "miss_lookup_ms": statistics.median(times),
    }

def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    sd = math.sqrt(var_d)
    if sd == 0.0:
        return mean_d, 0.0, (float("inf") if mean_d > 0 else float("-inf") if mean_d < 0 else 0.0)
    return mean_d, sd, mean_d / (sd / math.sqrt(n))

def main():
    out_dir = Path(__file__).resolve().parent
    raw = {str(lf): {s: [] for s in ("linear", "quadratic", "double")} for lf in LOADS}
    for lf in LOADS:
        n_keys = int(M * lf)
        for seed in SEEDS:
            rng = random.Random(seed * 100 + int(lf * 100))
            keys = rng.sample(range(1, 5_000_000), n_keys)
            key_set = set(keys)
            misses = []
            while len(misses) < N_MISSES:
                c = rng.randint(5_000_001, 10_000_000)
                if c not in key_set:
                    misses.append(c)
            for s in ("linear", "quadratic", "double"):
                raw[str(lf)][s].append(run_scheme(s, keys, misses))

    summary = {}
    for lf in LOADS:
        k = str(lf)
        summary[k] = {}
        for s in ("linear", "quadratic", "double"):
            rows = raw[k][s]
            mp = [r["avg_miss_probes"] for r in rows]
            ms = [r["miss_lookup_ms"] for r in rows]
            summary[k][s] = {
                "mean_ins_probes": sum(r["avg_ins_probes"] for r in rows) / len(rows),
                "mean_miss_probes": statistics.mean(mp),
                "sd_miss_probes": statistics.stdev(mp),
                "mean_miss_ms": statistics.mean(ms),
                "sd_miss_ms": statistics.stdev(ms),
            }
        lin_p = [r["avg_miss_probes"] for r in raw[k]["linear"]]
        quad_p = [r["avg_miss_probes"] for r in raw[k]["quadratic"]]
        dbl_p = [r["avg_miss_probes"] for r in raw[k]["double"]]
        lin_t = [r["miss_lookup_ms"] for r in raw[k]["linear"]]
        dbl_t = [r["miss_lookup_ms"] for r in raw[k]["double"]]
        mp_d, mp_sd, mp_t = paired_t(lin_p, dbl_p)
        mt_d, mt_sd, mt_t = paired_t(lin_t, dbl_t)
        qp_d, qp_sd, qp_t = paired_t(quad_p, dbl_p)
        summary[k]["paired_linear_minus_double"] = {
            "miss_probes_diff": mp_d, "miss_probes_sd": mp_sd, "miss_probes_t": mp_t,
            "probe_reduction_pct": 100.0 * mp_d / summary[k]["linear"]["mean_miss_probes"],
            "miss_ms_diff": mt_d, "miss_ms_sd": mt_sd, "miss_ms_t": mt_t,
        }
        summary[k]["paired_quadratic_minus_double"] = {
            "miss_probes_diff": qp_d, "miss_probes_sd": qp_sd, "miss_probes_t": qp_t,
        }

    h1a = (summary["0.92"]["paired_linear_minus_double"]["probe_reduction_pct"] >= 40.0
           and summary["0.92"]["paired_linear_minus_double"]["miss_probes_t"] > T_CRIT)
    h1b_all = all(summary[str(lf)]["paired_linear_minus_double"]["miss_ms_t"] > T_CRIT for lf in LOADS)
    if h1a and h1b_all:
        verdict = "成立"
    elif h1a and not h1b_all:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    res = {
        "batch": "20270102-gem-101y7", "project": "P11", "table_size": M, "n_misses": N_MISSES,
        "timing_reps_median": TIMING_REPS, "seeds": SEEDS, "t_crit_df11_005": T_CRIT,
        "h1a_high_load_probe_reduction_pass": h1a, "h1b_all_load_latency_win_pass": h1b_all,
        "verdict": verdict, "summary": summary,
        "per_seed_miss_probes": {str(lf): {s: [round(r["avg_miss_probes"], 4) for r in raw[str(lf)][s]] for s in ("linear", "quadratic", "double")} for lf in LOADS},
        "per_seed_miss_ms": {str(lf): {s: [round(r["miss_lookup_ms"], 4) for r in raw[str(lf)][s]] for s in ("linear", "quadratic", "double")} for lf in LOADS},
    }
    (out_dir / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    colors = {"linear": "#ef4444", "quadratic": "#f59e0b", "double": "#10b981"}
    labels = {"linear": "Linear Probing", "quadratic": "Quadratic (Triangular)", "double": "Double Hashing"}
    for s in ("linear", "quadratic", "double"):
        ax1.errorbar(LOADS, [summary[str(lf)][s]["mean_miss_probes"] for lf in LOADS],
                     yerr=[summary[str(lf)][s]["sd_miss_probes"] for lf in LOADS],
                     marker="o", capsize=3, lw=2.2, color=colors[s], label=labels[s])
        ax2.errorbar(LOADS, [summary[str(lf)][s]["mean_miss_ms"] for lf in LOADS],
                     yerr=[summary[str(lf)][s]["sd_miss_ms"] for lf in LOADS],
                     marker="s", capsize=3, lw=2.2, color=colors[s], label=labels[s])
    ax1.set_title("Unsuccessful Lookup Probes vs α (M=4096, 12 Seeds ±SD)")
    ax1.set_xlabel("Load Factor α"); ax1.set_ylabel("Mean Probes / Miss"); ax1.grid(True, alpha=0.3); ax1.legend()
    ax2.set_title(f"{N_MISSES:,}-Miss Lookup Latency (ms, median of {TIMING_REPS} reps)")
    ax2.set_xlabel("Load Factor α"); ax2.set_ylabel("Mean Time (ms)"); ax2.grid(True, alpha=0.3); ax2.legend()
    fig.suptitle(f"P11 Open-Addressing Hash Probing — Verdict: {'Supported' if verdict=='成立' else 'Conditionally Supported' if verdict=='有条件成立' else 'Falsified'}", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    print(f"P11 V3 DONE verdict={verdict} alpha0.92_probe_red={summary['0.92']['paired_linear_minus_double']['probe_reduction_pct']:.1f}% t={summary['0.92']['paired_linear_minus_double']['miss_probes_t']:.2f} h1b_all={h1b_all}")

if __name__ == "__main__":
    main()
