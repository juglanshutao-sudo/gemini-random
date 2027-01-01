#!/usr/bin/env python3
"""Batch 101 P13 (V3): Random-Walk MH MCMC vs Exact Component-wise Gibbs, Indep-MH, SNIS & Rejection Sampling on 2D Bimodal Posterior (12-seed Lab)."""
import json, math, random, statistics
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(10131, 10143))
BUDGET = 4000
T_CRIT = 2.201
# Target: 0.5 * N((-2,-2), I) + 0.5 * N((2,2), I) -> True E[x]=0.0, True E[x^2]=5.0
TRUE_MEAN = 0.0
TRUE_M2 = 5.0

def target_pdf(x, y):
    c = 1.0 / (2.0 * math.pi)
    p1 = math.exp(-0.5 * ((x + 2.0) ** 2 + (y + 2.0) ** 2))
    p2 = math.exp(-0.5 * ((x - 2.0) ** 2 + (y - 2.0) ** 2))
    return 0.5 * c * (p1 + p2)

def prop_pdf(x, y, s=2.6):
    return math.exp(-0.5 * (x * x + y * y) / (s * s)) / (2.0 * math.pi * s * s)

def run_rw_mh(rng, sigma=0.8):
    x, y = -2.0, -2.0
    px = target_pdf(x, y)
    xs = []
    burn = 400
    acc_cnt = 0
    for step in range(BUDGET):
        nx = x + rng.gauss(0.0, sigma)
        ny = y + rng.gauss(0.0, sigma)
        pn = target_pdf(nx, ny)
        if pn >= px or rng.random() < pn / max(px, 1e-300):
            x, y, px = nx, ny, pn
            acc_cnt += 1
        if step >= burn:
            xs.append(x)
    m1 = sum(xs) / len(xs)
    m2 = sum(v * v for v in xs) / len(xs)
    return abs(m1 - TRUE_MEAN), abs(m2 - TRUE_M2), acc_cnt / BUDGET

def run_gibbs(rng):
    # Exact component-wise Gibbs sampler for p(x|y) and p(y|x):
    # p(z=+1 | y) = sigmoid(4*y), where x|(z,y) ~ N(2*z, 1)
    x, y = -2.0, -2.0
    xs = []
    burn = 400
    for step in range(BUDGET):
        # Sample x | y
        p_pos_x = 1.0 / (1.0 + math.exp(-4.0 * y))
        mx = 2.0 if rng.random() < p_pos_x else -2.0
        x = rng.gauss(mx, 1.0)
        # Sample y | x
        p_pos_y = 1.0 / (1.0 + math.exp(-4.0 * x))
        my = 2.0 if rng.random() < p_pos_y else -2.0
        y = rng.gauss(my, 1.0)
        if step >= burn:
            xs.append(x)
    m1 = sum(xs) / len(xs)
    m2 = sum(v * v for v in xs) / len(xs)
    return abs(m1 - TRUE_MEAN), abs(m2 - TRUE_M2), 1.0

def run_indep_mh(rng, s=2.6):
    x, y = rng.gauss(0.0, s), rng.gauss(0.0, s)
    px = target_pdf(x, y); qx = prop_pdf(x, y, s)
    xs = []
    burn = 400
    acc_cnt = 0
    for step in range(BUDGET):
        nx, ny = rng.gauss(0.0, s), rng.gauss(0.0, s)
        pn = target_pdf(nx, ny); qn = prop_pdf(nx, ny, s)
        acc = (pn * qx) / max(px * qn, 1e-300)
        if acc >= 1.0 or rng.random() < acc:
            x, y, px, qx = nx, ny, pn, qn
            acc_cnt += 1
        if step >= burn:
            xs.append(x)
    m1 = sum(xs) / len(xs)
    m2 = sum(v * v for v in xs) / len(xs)
    return abs(m1 - TRUE_MEAN), abs(m2 - TRUE_M2), acc_cnt / BUDGET

def run_snis(rng, s=2.6):
    wsum = 0.0; wx = 0.0; wx2 = 0.0
    for _ in range(BUDGET):
        x, y = rng.gauss(0.0, s), rng.gauss(0.0, s)
        w = target_pdf(x, y) / max(prop_pdf(x, y, s), 1e-300)
        wsum += w; wx += w * x; wx2 += w * x * x
    m1 = wx / wsum; m2 = wx2 / wsum
    return abs(m1 - TRUE_MEAN), abs(m2 - TRUE_M2), 1.0

def run_rejection(rng, s=2.6):
    # Tight envelope M_env = 7.0 > sup(target_pdf / prop_pdf) ≈ 6.7687
    M_env = 7.0
    xs = []
    for _ in range(BUDGET):
        x, y = rng.gauss(0.0, s), rng.gauss(0.0, s)
        ratio = target_pdf(x, y) / (M_env * prop_pdf(x, y, s))
        assert ratio <= 1.0 + 1e-9, f"Envelope violated: {ratio}"
        if rng.random() < ratio:
            xs.append(x)
    if not xs:
        return 99.0, 99.0, 0.0
    m1 = sum(xs) / len(xs); m2 = sum(v * v for v in xs) / len(xs)
    return abs(m1 - TRUE_MEAN), abs(m2 - TRUE_M2), len(xs) / BUDGET

def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs); md = sum(diffs) / n
    sd = math.sqrt(sum((d - md) ** 2 for d in diffs) / (n - 1))
    if sd == 0.0:
        return md, 0.0, (float("inf") if md > 0 else float("-inf") if md < 0 else 0.0)
    return md, sd, md / (sd / math.sqrt(n))

def welch_t(a, b):
    ma, mb = statistics.mean(a), statistics.mean(b)
    va, vb = statistics.variance(a), statistics.variance(b)
    se = math.sqrt(va / len(a) + vb / len(b))
    if se == 0.0:
        return 0.0
    return (ma - mb) / se

def main():
    out_dir = Path(__file__).resolve().parent
    methods = {"rw_mh": run_rw_mh, "gibbs": run_gibbs, "indep_mh": run_indep_mh, "snis": run_snis, "rejection": run_rejection}
    e1 = {k: [] for k in methods}; e2 = {k: [] for k in methods}; acc = {k: [] for k in methods}
    for seed in SEEDS:
        for midx, (name, fn) in enumerate(methods.items()):
            a1, a2, ar = fn(random.Random(seed * 31 + midx * 17))
            e1[name].append(a1); e2[name].append(a2); acc[name].append(ar)

    summary = {}
    for k in methods:
        summary[k] = {
            "mean_abs_err_E_x": statistics.mean(e1[k]),
            "sd_abs_err_E_x": statistics.stdev(e1[k]),
            "mean_abs_err_E_x2": statistics.mean(e2[k]),
            "sd_abs_err_E_x2": statistics.stdev(e2[k]),
            "mean_acceptance_rate": statistics.mean(acc[k]),
        }
    t_snis_vs_rw = paired_t(e1["snis"], e1["rw_mh"])[2]
    t_rej_vs_rw = paired_t(e1["rejection"], e1["rw_mh"])[2]
    t_rw_worse_than_snis = paired_t(e1["rw_mh"], e1["snis"])[2]
    welch_rw_vs_snis = welch_t(e1["rw_mh"], e1["snis"])
    welch_gibbs_vs_snis = welch_t(e1["gibbs"], e1["snis"])
    if t_snis_vs_rw > T_CRIT and t_rej_vs_rw > T_CRIT:
        verdict = "成立"
    elif t_snis_vs_rw > T_CRIT or t_rej_vs_rw > T_CRIT:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "batch": "20270102-gem-101y7", "project": "P13", "budget": BUDGET, "seeds": SEEDS,
        "t_crit_df11_005": T_CRIT, "verdict": verdict,
        "t_snis_minus_rw_mh": t_snis_vs_rw, "t_rej_minus_rw_mh": t_rej_vs_rw,
        "t_rw_mh_minus_snis": t_rw_worse_than_snis,
        "welch_t_rw_mh_minus_snis": welch_rw_vs_snis,
        "welch_t_gibbs_minus_snis": welch_gibbs_vs_snis,
        "summary": summary,
        "per_seed_err_E_x": {k: [round(v, 5) for v in e1[k]] for k in methods},
    }
    (out_dir / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.6), dpi=150)
    names = ["RW-MH\n(σ=0.8)", "Gibbs\n(Exact)", "Indep-MH\n(σ=2.6)", "SNIS\n(σ=2.6)", "Rejection\n(M=7)"]
    keys = ["rw_mh", "gibbs", "indep_mh", "snis", "rejection"]
    cols = ["#ef4444", "#8b5cf6", "#3b82f6", "#10b981", "#f59e0b"]
    ax1.bar(names, [summary[k]["mean_abs_err_E_x"] for k in keys], yerr=[summary[k]["sd_abs_err_E_x"] for k in keys], capsize=3, color=cols)
    ax1.set_title("Posterior Mean |Ê[x] - 0| Error (B=4000, 12 Seeds ±SD)"); ax1.set_ylabel("Mean Absolute Error"); ax1.grid(True, axis="y", alpha=0.3)
    ax2.bar(names, [summary[k]["mean_abs_err_E_x2"] for k in keys], yerr=[summary[k]["sd_abs_err_E_x2"] for k in keys], capsize=3, color=cols)
    ax2.set_title("Posterior 2nd Moment |Ê[x²] - 5| Error (12 Seeds ±SD)"); ax2.set_ylabel("Mean Absolute Error"); ax2.grid(True, axis="y", alpha=0.3)
    fig.suptitle(f"P13 Bimodal Posterior Sampling (RW-MH Mode-Trapping vs Gibbs/SNIS) — Verdict: {'Supported' if verdict=='成立' else 'Partially Supported' if verdict=='部分成立' else 'Falsified'}", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    print(f"P13 V3 DONE verdict={verdict} E[x]_err: rw_mh={summary['rw_mh']['mean_abs_err_E_x']:.4f}, gibbs={summary['gibbs']['mean_abs_err_E_x']:.4f}, snis={summary['snis']['mean_abs_err_E_x']:.4f}, rej={summary['rejection']['mean_abs_err_E_x']:.4f} (acc={summary['rejection']['mean_acceptance_rate']*100:.1f}%)")

if __name__ == "__main__":
    main()
