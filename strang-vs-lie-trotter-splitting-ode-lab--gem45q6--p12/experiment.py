#!/usr/bin/env python3
"""Exploratory Experiment P12 (V3): Strang 2nd-Order Splitting vs Lie-Trotter, Explicit RK2, and Crank-Nicolson (20-step parity)."""
import json
import math
from pathlib import Path
import numpy as np
from scipy.linalg import expm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4501, 4513))
N_STEPS = 20
T_END = 1.0
T_CRIT = 2.201
FLOOR = 1e-14

def plot_two_panel(out_path, suptitle, panels, labels, keys, colors, ylabel, metric_key, std_key):
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.7), dpi=150)
    for ax, (s, title) in zip(axes, panels):
        means = [s[k][metric_key] for k in keys]
        stds = [s[k][std_key] for k in keys]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, edgecolor="#1e293b", alpha=0.92, error_kw={"elinewidth": 1.3})
        lo = min(m - sd for m, sd in zip(means, stds))
        hi = max(m + sd for m, sd in zip(means, stds))
        span = max(hi - lo, 1.0)
        pad = 0.05 * span
        ax.set_ylim(min(0.0, lo - 0.18 * span), max(0.0, hi + 0.18 * span))
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel(ylabel)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.tick_params(axis="x", labelsize=9)
        for bar, m, sd in zip(bars, means, stds):
            if m < 0:
                ax.text(bar.get_x() + bar.get_width()/2, m - sd - pad, f"{m:.2f}", ha="center", va="top", fontsize=8.5, fontweight="bold")
            else:
                ax.text(bar.get_x() + bar.get_width()/2, m + sd + pad, f"{m:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    fig.suptitle(suptitle, fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()


def solve_all(A, B, u0):
    dt = T_END / N_STEPS
    n = len(u0)
    exact = expm(T_END * (A + B)) @ u0
    norm_ex = float(np.linalg.norm(exact)) + 1e-15

    eA2 = expm(0.5 * dt * A)
    eB = expm(dt * B)
    M_strang = eA2 @ eB @ eA2
    u_st = u0.copy()
    for _ in range(N_STEPS):
        u_st = M_strang @ u_st

    M_lt = expm(dt * A) @ eB
    u_lt = u0.copy()
    for _ in range(N_STEPS):
        u_lt = M_lt @ u_lt

    C = A + B
    u_rk2 = u0.copy()
    for _ in range(N_STEPS):
        k1 = C @ u_rk2
        k2 = C @ (u_rk2 + 0.5 * dt * k1)
        u_rk2 = u_rk2 + dt * k2

    I = np.eye(n)
    M_cn = np.linalg.solve(I - 0.5 * dt * C, I + 0.5 * dt * C)
    u_cn = u0.copy()
    for _ in range(N_STEPS):
        u_cn = M_cn @ u_cn

    out = {}
    for name, u in [("Strang_Split", u_st), ("Lie_Trotter", u_lt), ("Explicit_RK2", u_rk2), ("Crank_Nicolson", u_cn)]:
        err = float(np.linalg.norm(u - exact)) / norm_ex
        if not math.isfinite(err):
            err = 1e6
        cens = err <= FLOOR
        out[name] = (math.log10(max(err, FLOOR)), cens)
    return out

def run_regime(regime):
    methods = ["Strang_Split", "Lie_Trotter", "Explicit_RK2", "Crank_Nicolson"]
    per_seed = {m: [] for m in methods}
    cens = {m: 0 for m in methods}
    for sd in SEEDS:
        rng = np.random.default_rng(sd)
        n = 6
        if regime == "noncommuting_stiff":
            diag_a = -rng.uniform(2.0, 12.0, size=n)
            A = np.diag(diag_a)
            R = rng.normal(0.0, 1.0, size=(n, n))
            B = 0.5 * (R - R.T)
        else:
            Q, _ = np.linalg.qr(rng.normal(size=(n, n)))
            A = Q @ np.diag(-rng.uniform(0.3, 1.5, size=n)) @ Q.T
            R = rng.normal(0.0, 0.8, size=(n, n))
            B = 0.5 * (R - R.T)
        u0 = rng.normal(size=n)
        u0 /= np.linalg.norm(u0)
        res = solve_all(A, B, u0)
        for m in methods:
            v, c = res[m]
            per_seed[m].append(round(v, 5))
            cens[m] += int(c)
    summary = {}
    for m in methods:
        arr = np.array(per_seed[m])
        summary[m] = {
            "n_steps": N_STEPS,
            "mean_log10_rel_err": round(float(arr.mean()), 4),
            "std_log10_rel_err": round(float(arr.std(ddof=1)), 4),
            "floor_censored_seeds": cens[m],
        }
    paired = {}
    st_arr = np.array(per_seed["Strang_Split"])
    for b in methods[1:]:
        diff = st_arr - np.array(per_seed[b])
        md = float(diff.mean())
        sd_d = float(diff.std(ddof=1))
        t = md / (sd_d / math.sqrt(len(diff))) if sd_d > 0 else 0.0
        paired[b] = {"mean_diff": round(md, 5), "std_diff": round(sd_d, 5), "t_stat": round(t, 4)}
    return {"summary": summary, "paired_t_strang_minus_baseline": paired, "per_seed_log10_rel_err": per_seed}

def main():
    r1 = run_regime("noncommuting_stiff")
    r2 = run_regime("mild_nonstiff")
    w1 = sum(1 for v in r1["paired_t_strang_minus_baseline"].values() if v["t_stat"] < -T_CRIT)
    w2 = sum(1 for v in r2["paired_t_strang_minus_baseline"].values() if v["t_stat"] < -T_CRIT)
    verdict, verdict_zh = ("SUPPORTED", "成立") if (w1 == 3 and w2 == 3) else (("CONDITIONALLY SUPPORTED", "有条件成立") if (w1 == 3 and w2 < 3) else (("PARTIALLY SUPPORTED", "部分成立") if (w1 >= 1 or w2 >= 1) else ("REFUTED", "已否证")))
    out = {
        "experiment": "strang_vs_lie_trotter_rk2_crank_nicolson_20steps",
        "seeds": SEEDS,
        "n_steps": N_STEPS,
        "cost_note": "20-step parity with strong 2nd-order A-stable Crank-Nicolson baseline; splitting assumes cheap exact sub-propagators exp(dt*A) and exp(dt*B) (precomputed once for linear constant-coefficient ODEs).",
        "t_crit_df11": T_CRIT,
        "regimes": {"noncommuting_stiff": r1, "mild_nonstiff": r2},
        "wins": {"noncommuting_stiff": w1, "mild_nonstiff": w2},
        "verdict": verdict,
        "verdict_zh": verdict_zh,
        "verdict_reason": f"At 20-step parity against strong 2nd-order baselines (including A-stable Crank-Nicolson), Strang splitting wins {w1}/3 baselines on non-commuting stiff ODEs and {w2}/3 on mild non-stiff ODEs (assuming exact sub-propagators).",
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    plot_two_panel(
        Path(__file__).with_name("benchmark_plot.png"),
        f"P12: Strang Splitting vs Lie-Trotter / RK2 / Crank-Nicolson (12 Seeds, Verdict: {verdict})",
        [(r1["summary"], "Non-Commuting Stiff ODE (20 Steps)"), (r2["summary"], "Mild Non-Stiff ODE (20 Steps)")],
        ["Strang Split", "Lie-Trotter", "Explicit RK2", "Crank-Nicolson"],
        ["Strang_Split", "Lie_Trotter", "Explicit_RK2", "Crank_Nicolson"],
        ["#2563eb", "#0ea5e9", "#f59e0b", "#64748b"],
        "Mean log10(Rel L2 Error) [lower is better]", "mean_log10_rel_err", "std_log10_rel_err"
    )
    print(f"P12 V3 DONE | verdict={verdict_zh} | w1={w1}/3, w2={w2}/3 | cens={sum(v['floor_censored_seeds'] for r in out['regimes'].values() for v in r['summary'].values())}")

if __name__ == "__main__":
    main()
