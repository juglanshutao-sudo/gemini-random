#!/usr/bin/env python3
"""Exploratory R&D (P12): Montgomery vs Barrett vs Native vs Shift-Add Modular Multiplication.
12-seed reproducible benchmark across 64/128/256-bit odd moduli (df=11, t_crit=2.201).
"""
import json
import math
import os
import random
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(9221, 9233))
T_CRIT = 2.201
EN_VERDICT = {"成立": "Confirmed", "有条件成立": "Conditionally Confirmed", "部分成立": "Partially Confirmed", "已否证": "Refuted"}
OPS_PER_TRIAL = 20000
SHIFT_ADD_SCALE = 10  # Run Shift-Add for OPS_PER_TRIAL // 10 and scale linearly to keep runtime fast & low-jitter
BIT_WIDTHS = [64, 128, 256]


class MontgomeryCtx:
    def __init__(self, mod: int):
        self.m = mod
        self.r_bits = mod.bit_length()
        self.r_mask = (1 << self.r_bits) - 1
        self.r = 1 << self.r_bits
        self.m_inv = (-pow(mod, -1, self.r)) & self.r_mask
        self.r2 = (self.r * self.r) % mod

    def reduce(self, t: int) -> int:
        u = ((t & self.r_mask) * self.m_inv) & self.r_mask
        x = (t + u * self.m) >> self.r_bits
        return x - self.m if x >= self.m else x

    def to_mont(self, a: int) -> int:
        return self.reduce(a * self.r2)

    def from_mont(self, a_bar: int) -> int:
        return self.reduce(a_bar)

    def mul(self, a_bar: int, b_bar: int) -> int:
        return self.reduce(a_bar * b_bar)


class BarrettCtx:
    def __init__(self, mod: int):
        self.m = mod
        self.k = mod.bit_length()
        self.mu = (1 << (2 * self.k)) // mod

    def mul(self, a: int, b: int) -> int:
        x = a * b
        q = ((x >> (self.k - 1)) * self.mu) >> (self.k + 1)
        r = x - q * self.m
        while r >= self.m:
            r -= self.m
        while r < 0:
            r += self.m
        return r


def shift_add_modmul(a: int, b: int, m: int) -> int:
    res = 0
    a %= m
    while b > 0:
        if b & 1:
            res += a
            if res >= m:
                res -= m
        a <<= 1
        if a >= m:
            a -= m
        b >>= 1
    return res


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
    methods = ["Native (a*b)%m", "Montgomery", "Barrett", "Shift-Add"]
    results = {b: {m: [] for m in methods} for b in BIT_WIDTHS}

    # Warmup
    _ = shift_add_modmul(12345, 67891, 999983)
    sa_ops = OPS_PER_TRIAL // SHIFT_ADD_SCALE
    for b in BIT_WIDTHS:
        for seed in SEEDS:
            rng = random.Random(seed * 1000 + b)
            mod = rng.getrandbits(b) | (1 << (b - 1)) | 1
            xs = [rng.randrange(1, mod) for _ in range(OPS_PER_TRIAL)]
            ys = [rng.randrange(1, mod) for _ in range(OPS_PER_TRIAL)]

            # Native
            t0 = time.perf_counter()
            acc_nat = 1
            for x, y in zip(xs, ys):
                acc_nat = (acc_nat * x + y) % mod
            dt_nat = (time.perf_counter() - t0) * 1000.0

            # Montgomery (domain-resident amortized benchmark: pre-converted operands, 20,000 chained ops in Montgomery form)
            mc = MontgomeryCtx(mod)
            xs_m = [mc.to_mont(x) for x in xs]
            ys_m = [mc.to_mont(y) for y in ys]
            t0 = time.perf_counter()
            acc_m = mc.to_mont(1)
            for xm, ym in zip(xs_m, ys_m):
                acc_m = mc.mul(acc_m, xm) + ym
                if acc_m >= mod:
                    acc_m -= mod
            acc_m_out = mc.from_mont(acc_m)
            dt_mont = (time.perf_counter() - t0) * 1000.0
            assert acc_m_out == acc_nat, f"Montgomery mismatch at b={b}, seed={seed}"

            # Barrett
            bc = BarrettCtx(mod)
            t0 = time.perf_counter()
            acc_bar = 1
            for x, y in zip(xs, ys):
                acc_bar = bc.mul(acc_bar, x) + y
                if acc_bar >= mod:
                    acc_bar -= mod
            dt_bar = (time.perf_counter() - t0) * 1000.0
            assert acc_bar == acc_nat, f"Barrett mismatch at b={b}, seed={seed}"

            # Shift-Add (measured on first sa_ops with exact prefix correctness check, scaled to OPS_PER_TRIAL)
            acc_nat_prefix = 1
            for x, y in zip(xs[:sa_ops], ys[:sa_ops]):
                acc_nat_prefix = (acc_nat_prefix * x + y) % mod
            t0 = time.perf_counter()
            acc_sa = 1
            for x, y in zip(xs[:sa_ops], ys[:sa_ops]):
                acc_sa = shift_add_modmul(acc_sa, x, mod) + y
                if acc_sa >= mod:
                    acc_sa -= mod
            dt_sa = (time.perf_counter() - t0) * 1000.0 * SHIFT_ADD_SCALE
            assert acc_sa == acc_nat_prefix, f"Shift-Add mismatch at b={b}, seed={seed}"

            results[b]["Native (a*b)%m"].append(dt_nat)
            results[b]["Montgomery"].append(dt_mont)
            results[b]["Barrett"].append(dt_bar)
            results[b]["Shift-Add"].append(dt_sa)

    summary = {
        str(b): {
            m: {"mean_ms": float(np.mean(results[b][m])), "std_ms": float(np.std(results[b][m], ddof=1))}
            for m in methods
        }
        for b in BIT_WIDTHS
    }
    tests = {
        "mont_vs_barrett_256": paired_t(results[256]["Montgomery"], results[256]["Barrett"]),
        "mont_vs_native_256": paired_t(results[256]["Montgomery"], results[256]["Native (a*b)%m"]),
        "mont_vs_shiftadd_256": paired_t(results[256]["Montgomery"], results[256]["Shift-Add"]),
    }

    mont_faster_barrett = tests["mont_vs_barrett_256"]["significant"] and tests["mont_vs_barrett_256"]["mean_diff"] < 0
    native_faster_mont = tests["mont_vs_native_256"]["significant"] and tests["mont_vs_native_256"]["mean_diff"] > 0
    mont_faster_sa = tests["mont_vs_shiftadd_256"]["significant"] and tests["mont_vs_shiftadd_256"]["mean_diff"] < 0

    if mont_faster_barrett and native_faster_mont and mont_faster_sa:
        verdict = "有条件成立"
    elif mont_faster_sa and (mont_faster_barrett or native_faster_mont):
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "seeds": SEEDS,
        "ops_per_trial": OPS_PER_TRIAL,
        "shift_add_measured_ops": sa_ops,
        "montgomery_timing_scope": "domain-resident amortized over 20,000 chained modular multiplications (operand pre-conversion excluded from inner loop; entry/exit accumulator conversion included)",
        "bit_widths": BIT_WIDTHS,
        "t_crit_df11": T_CRIT,
        "summary": summary,
        "paired_t_tests": tests,
        "verdict": verdict,
    }
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    # Plot (2 subplots: log-scale all 4 methods + linear zoom of Native/Mont/Barrett)
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.6), dpi=140)
    x = np.arange(len(BIT_WIDTHS))
    w = 0.2
    colors = ["#10b981", "#2563eb", "#f59e0b", "#ef4444"]
    for idx, m in enumerate(methods):
        means = [summary[str(b)][m]["mean_ms"] for b in BIT_WIDTHS]
        stds = [summary[str(b)][m]["std_ms"] for b in BIT_WIDTHS]
        axes[0].bar(x + (idx - 1.5) * w, means, w, yerr=stds, capsize=3, label=m, color=colors[idx], edgecolor="#111827")
    axes[0].set_yscale("log")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([f"{b}-bit" for b in BIT_WIDTHS])
    axes[0].set_ylabel("Wall Time per 20,000 Ops (ms, log scale)")
    axes[0].set_title("All 4 Baselines (Log Scale)", fontsize=10.5)
    axes[0].legend(fontsize=8.2, loc="upper left")
    axes[0].grid(axis="y", alpha=0.3)

    fast_methods = ["Native (a*b)%m", "Montgomery", "Barrett"]
    w2 = 0.24
    top_fast = max(summary[str(b)][m]["mean_ms"] + summary[str(b)][m]["std_ms"] for b in BIT_WIDTHS for m in fast_methods)
    for idx, m in enumerate(fast_methods):
        means = [summary[str(b)][m]["mean_ms"] for b in BIT_WIDTHS]
        stds = [summary[str(b)][m]["std_ms"] for b in BIT_WIDTHS]
        bars = axes[1].bar(x + (idx - 1) * w2, means, w2, yerr=stds, capsize=3, label=m, color=colors[idx], edgecolor="#111827")
        for bar, val, sd in zip(bars, means, stds):
            axes[1].text(bar.get_x() + bar.get_width()/2, val + sd + top_fast * 0.018, f"{val:.1f}", ha="center", va="bottom", fontsize=7.8)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels([f"{b}-bit" for b in BIT_WIDTHS])
    axes[1].set_ylabel("Wall Time per 20,000 Ops (ms)")
    axes[1].set_title("Fast Reduction Zoom (Linear Scale)", fontsize=10.5)
    axes[1].legend(fontsize=8.2, loc="upper left")
    axes[1].grid(axis="y", alpha=0.3)
    axes[1].set_ylim(0, top_fast * 1.28)

    fig.suptitle(f"P12: Montgomery vs Barrett vs Native Modular Multiplication (12 Seeds, Verdict: {EN_VERDICT[verdict]})", fontsize=11.5, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print(f"P12 DONE: verdict={verdict}, 256b Native={summary['256']['Native (a*b)%m']['mean_ms']:.2f}ms, Mont={summary['256']['Montgomery']['mean_ms']:.2f}ms, Barrett={summary['256']['Barrett']['mean_ms']:.2f}ms, ShiftAdd={summary['256']['Shift-Add']['mean_ms']:.1f}ms")
    for k, v in tests.items():
        print(f"  {k}: mean_diff={v['mean_diff']:.3f}ms, t={v['t_stat']:.2f}, sig={v['significant']}")


if __name__ == "__main__":
    run()
