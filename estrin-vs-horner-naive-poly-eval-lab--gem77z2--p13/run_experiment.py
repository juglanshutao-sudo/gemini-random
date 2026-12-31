#!/usr/bin/env python3
"""P13: Estrin Parallel-Tree vs Horner vs Naive Polynomial Evaluation Lab (Batch 77)."""
import json
import math
import random
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(7701, 7713))
T_CRIT = 2.201
EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}


def horner_eval(coeffs, x):
    acc = 0.0
    for c in reversed(coeffs):
        acc = acc * x + c
    return acc

def estrin_eval(coeffs, x):
    cur = coeffs
    xp = x
    while len(cur) > 1:
        nxt = []
        n = len(cur)
        i = 0
        while i + 1 < n:
            nxt.append(cur[i] + cur[i + 1] * xp)
            i += 2
        if i < n:
            nxt.append(cur[i])
        cur = nxt
        xp *= xp
    return cur[0]

def naive_eval(coeffs, x):
    s = 0.0
    for k, c in enumerate(coeffs):
        s += c * (x ** k)
    return s

def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = sum(d) / len(d)
    var = sum((x - m) ** 2 for x in d) / (len(d) - 1)
    if var <= 1e-18:
        t = 0.0 if abs(m) <= 1e-18 else (1e9 if m > 0 else -1e9)
    else:
        t = m / math.sqrt(var / len(d))
    return m, t, abs(t) > T_CRIT

def main():
    degrees = [15, 63, 255]
    reps = 400
    summary = {}
    for deg in degrees:
        t_hor, t_est, t_nai, max_errs = [], [], [], []
        for s in SEEDS:
            rng = random.Random(s * 1000 + deg)
            coeffs = [rng.uniform(-1.0, 1.0) for _ in range(deg + 1)]
            xs = [rng.uniform(-0.85, 0.85) for _ in range(reps)]

            t0 = time.perf_counter()
            vh = [horner_eval(coeffs, x) for x in xs]
            t1 = time.perf_counter()

            t2 = time.perf_counter()
            ve = [estrin_eval(coeffs, x) for x in xs]
            t3 = time.perf_counter()

            t4 = time.perf_counter()
            vn = [naive_eval(coeffs, x) for x in xs]
            t5 = time.perf_counter()

            err_eh = max(abs(a - b) for a, b in zip(vh, ve))
            err_nh = max(abs(a - b) for a, b in zip(vh, vn))
            assert err_eh < 1e-11 and err_nh < 1e-11, (deg, err_eh, err_nh)
            t_hor.append((t1 - t0) * 1000.0)
            t_est.append((t3 - t2) * 1000.0)
            t_nai.append((t5 - t4) * 1000.0)
            max_errs.append(err_eh)

        d_eh, t_eh, sig_eh = paired_t(t_est, t_hor)
        d_en, t_en, sig_en = paired_t(t_est, t_nai)
        summary[f"d={deg}"] = {
            "degree": deg,
            "horner_depth": deg,
            "estrin_depth": int(math.ceil(math.log2(deg + 1))),
            "horner_ms": float(np.mean(t_hor)), "horner_std": float(np.std(t_hor, ddof=1)),
            "estrin_ms": float(np.mean(t_est)), "estrin_std": float(np.std(t_est, ddof=1)),
            "naive_ms": float(np.mean(t_nai)), "naive_std": float(np.std(t_nai, ddof=1)),
            "max_abs_diff_estrin_horner": float(max(max_errs)),
            "estrin_minus_horner_ms": float(d_eh), "t_estrin_vs_horner": float(t_eh), "sig_eh": bool(sig_eh),
            "t_estrin_vs_naive": float(t_en), "sig_en": bool(sig_en),
        }

    # Hypothesis H1 tested: "Estrin's O(log d) dependency tree achieves faster wall-clock time than Horner in pure scalar Python"
    estrin_beats_horner = any(summary[f"d={d}"]["estrin_ms"] < summary[f"d={d}"]["horner_ms"] and summary[f"d={d}"]["sig_eh"] for d in degrees)
    verdict = "成立" if all(summary[f"d={d}"]["estrin_ms"] < summary[f"d={d}"]["horner_ms"] and summary[f"d={d}"]["sig_eh"] for d in degrees) else ("部分成立" if estrin_beats_horner else "已否证")

    out = {"project": "P13-estrin-vs-horner-naive-poly-eval", "seeds": len(SEEDS), "reps_per_seed": reps, "verdict": verdict, "regimes": summary}
    Path("estrin-vs-horner-naive-poly-eval-lab--gem77z2--p13/results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), dpi=150)
    x = np.arange(len(degrees))
    w = 0.26
    keys = [f"d={d}" for d in degrees]
    axes[0].bar(x - w, [summary[k]["horner_ms"] for k in keys], w, yerr=[summary[k]["horner_std"] for k in keys], label="Horner", color="#16a34a", capsize=3)
    axes[0].bar(x,     [summary[k]["estrin_ms"] for k in keys], w, yerr=[summary[k]["estrin_std"] for k in keys], label="Estrin", color="#2563eb", capsize=3)
    axes[0].bar(x + w, [summary[k]["naive_ms"] for k in keys], w, yerr=[summary[k]["naive_std"] for k in keys], label="Naive x**k", color="#dc2626", capsize=3)
    axes[0].set_xticks(x); axes[0].set_xticklabels(keys); axes[0].set_ylabel("Runtime (ms / 400 evals)")
    axes[0].set_title("Pure Python Scalar Wall-Clock Time"); axes[0].legend(fontsize=8); axes[0].grid(axis="y", alpha=0.3)

    axes[1].plot(degrees, [summary[k]["horner_depth"] for k in keys], "o-", color="#16a34a", lw=2, label="Horner Depth O(d)")
    axes[1].plot(degrees, [summary[k]["estrin_depth"] for k in keys], "s-", color="#2563eb", lw=2, label="Estrin Depth O(log2 d)")
    axes[1].set_xlabel("Polynomial Degree d"); axes[1].set_ylabel("Critical-Path FMA Depth")
    axes[1].set_title("Theoretical Dependency Depth"); axes[1].legend(fontsize=8); axes[1].grid(alpha=0.3)

    ratios = [summary[k]["estrin_ms"] / summary[k]["horner_ms"] for k in keys]
    axes[2].bar(x, ratios, 0.45, color="#dc2626")
    axes[2].axhline(1.0, color="#16a34a", ls="--", lw=1.2, label="Parity (1.0x)")
    axes[2].set_xticks(x); axes[2].set_xticklabels(keys)
    axes[2].set_ylabel("Estrin / Horner Runtime Ratio (>1 = slower)")
    axes[2].set_title("Scalar Interpreter Overhead Penalty"); axes[2].legend(fontsize=8); axes[2].grid(axis="y", alpha=0.3)

    fig.suptitle(f"P13 Polynomial Eval: Estrin vs Horner in Scalar Python | Verdict: {EN_VERDICT[verdict]}", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig("estrin-vs-horner-naive-poly-eval-lab--gem77z2--p13/benchmark_plot.png")
    print(f"P13 DONE | verdict={verdict} | d=255: Horner={summary['d=255']['horner_ms']:.2f}ms Estrin={summary['d=255']['estrin_ms']:.2f}ms Naive={summary['d=255']['naive_ms']:.2f}ms")

if __name__ == "__main__":
    main()
