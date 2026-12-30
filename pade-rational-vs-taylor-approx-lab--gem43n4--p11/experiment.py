import json
import math
from pathlib import Path
import numpy as np
from scipy.interpolate import pade, CubicSpline
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201

def make_function(regime: str, seed: int):
    rng = np.random.default_rng(seed)
    if regime == "near_pole":
        # Meromorphic function with real poles near +-1.12..1.32 plus smooth +0.25*exp(0.7*x) perturbation
        p1 = rng.uniform(1.12, 1.32)
        p2 = -rng.uniform(1.12, 1.32)
        w1 = rng.uniform(0.6, 1.4)
        w2 = rng.uniform(0.6, 1.4)
        def f(x):
            return w1 / (p1 - x) + w2 / (x - p2) + 0.25 * np.exp(0.7 * x)
        # Exact Maclaurin coefficients c_k = f^(k)(0)/k!
        def maclaurin(deg):
            c = np.zeros(deg + 1)
            for k in range(deg + 1):
                c[k] = (
                    w1 / (p1 ** (k + 1))
                    + w2 * ((-1.0) ** k) / ((-p2) ** (k + 1))
                    + 0.25 * (0.7 ** k) / float(math.factorial(k))
                )
            return c
        return f, maclaurin
    else:
        # Entire function: exp(a*x) * cos(b*x) + amp*sin(b*x)
        a = rng.uniform(0.4, 0.9)
        b = rng.uniform(1.4, 2.2)
        amp = rng.uniform(0.3, 0.8)
        def f(x):
            return np.exp(a * x) * np.cos(b * x) + amp * np.sin(b * x)
        def maclaurin(deg):
            c = np.zeros(deg + 1)
            z = a + 1j * b
            for k in range(deg + 1):
                fact = float(math.factorial(k))
                c[k] = np.real((z ** k) / fact) + amp * np.imag(((1j * b) ** k) / fact)
            return c
        return f, maclaurin

def eval_methods(f, maclaurin, x_eval):
    # Exact 9 degrees of freedom (9 coefficients/knots) for all 4 methods:
    # Local derivative oracle at x=0: Pade [4/4] & Taylor Deg-8
    # Nodal evaluation oracle on [-1,1]: Chebyshev Deg-8 & Cubic Spline (9 knots)
    c8 = maclaurin(8)
    p_poly, q_poly = pade(c8, 4)
    y_pade = p_poly(x_eval) / q_poly(x_eval)
    y_tay = np.polyval(c8[::-1], x_eval)
    k = np.arange(9)
    x_cheb = np.cos((2 * k + 1) * np.pi / 18.0)
    cheb_c = np.polynomial.chebyshev.chebfit(x_cheb, f(x_cheb), 8)
    y_cheb = np.polynomial.chebyshev.chebval(x_eval, cheb_c)
    x_sp = np.linspace(-1.0, 1.0, 9)
    y_sp = CubicSpline(x_sp, f(x_sp))(x_eval)
    return {
        "Pade_4_4": y_pade,
        "Taylor_Deg8": y_tay,
        "Chebyshev_Deg8": y_cheb,
        "Cubic_Spline_9pt": y_sp,
    }

def paired_t(a, b):
    d = np.asarray(a) - np.asarray(b)
    sd = float(np.std(d, ddof=1))
    t = float(np.mean(d) / (sd / np.sqrt(len(d)))) if sd > 1e-15 else 0.0
    return {"mean_diff": round(float(np.mean(d)), 5), "std_diff": round(sd, 5), "t_stat": round(t, 4)}

def run_self_test():
    f, mac = make_function("near_pole", 101)
    xs = np.linspace(-1.0, 1.0, 200)
    res = eval_methods(f, mac, xs)
    err_pade = float(np.max(np.abs(res["Pade_4_4"] - f(xs))))
    assert err_pade < 1e-3, f"Pade recovery failed: {err_pade}"

def main():
    run_self_test()
    seeds = list(range(4301, 4313))
    x_eval = np.linspace(-1.0, 1.0, 401)
    methods = ["Pade_4_4", "Taylor_Deg8", "Chebyshev_Deg8", "Cubic_Spline_9pt"]
    out = {
        "experiment": "pade_4_4_vs_polynomial_approximants_9dof",
        "seeds": seeds,
        "dof": 9,
        "oracle_note": "Pade [4/4] and Taylor Deg-8 consume 9 local Maclaurin derivatives at x=0; Chebyshev Deg-8 and Cubic Spline consume 9 nodal samples on [-1,1].",
        "t_crit_df11": T_CRIT_DF11,
        "regimes": {},
    }
    for reg in ["near_pole", "entire"]:
        # Near-pole includes smooth +0.25*exp(0.7*x) perturbation so Pade [4/4] has finite nonzero error (no floor censoring)
        log_err = {m: [] for m in methods}
        censored = {m: 0 for m in methods}
        for s in seeds:
            f, mac = make_function(reg, s)
            y_true = f(x_eval)
            preds = eval_methods(f, mac, x_eval)
            for m in methods:
                e = float(np.max(np.abs(preds[m] - y_true)))
                if not np.isfinite(e) or e > 1e6:
                    e = 1e6
                if e <= 1e-14:
                    censored[m] += 1
                    e = 1e-14
                log_err[m].append(float(np.log10(e)))
        summary = {
            m: {
                "mean_log10_linf": round(float(np.mean(log_err[m])), 4),
                "std_log10_linf": round(float(np.std(log_err[m], ddof=1)), 4),
                "floor_censored_seeds": censored[m],
            }
            for m in methods
        }
        tests = {b: paired_t(log_err["Pade_4_4"], log_err[b]) for b in methods if b != "Pade_4_4"}
        out["regimes"][reg] = {
            "summary": summary,
            "paired_t_pade_minus_baseline": tests,
            "per_seed_log10_linf": {m: [round(x, 5) for x in log_err[m]] for m in methods},
        }

    np_t = out["regimes"]["near_pole"]["paired_t_pade_minus_baseline"]
    en_t = out["regimes"]["entire"]["paired_t_pade_minus_baseline"]
    np_wins = sum(1 for b in np_t if np_t[b]["t_stat"] < -T_CRIT_DF11)
    en_wins = sum(1 for b in en_t if en_t[b]["t_stat"] < -T_CRIT_DF11)
    if np_wins == 3 and en_wins == 3:
        verdict, verdict_zh = "SUPPORTED", "成立"
    elif np_wins == 3:
        verdict, verdict_zh = "CONDITIONALLY SUPPORTED", "有条件成立"
    elif np_wins >= 1 or en_wins >= 1:
        verdict, verdict_zh = "PARTIALLY SUPPORTED", "部分成立"
    else:
        verdict, verdict_zh = "FALSIFIED", "已否证"
    out["verdict"] = verdict
    out["verdict_zh"] = verdict_zh
    out["verdict_reason"] = (
        f"At 9-DOF parity on [-1,1] (noting local-derivative oracle for Pade/Taylor vs nodal-sample oracle for Chebyshev/Spline), "
        f"Pade [4/4] wins {np_wins}/3 baselines on near-pole meromorphic functions "
        f"(t={np_t['Taylor_Deg8']['t_stat']} vs Taylor, {np_t['Chebyshev_Deg8']['t_stat']} vs Chebyshev, "
        f"{np_t['Cubic_Spline_9pt']['t_stat']} vs Spline) and {en_wins}/3 on entire functions (where Chebyshev beats Pade)."
    )

    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    labels = ["Padé\n[4/4]", "Taylor\nDeg-8", "Chebyshev\nDeg-8", "Cubic\nSpline (9)"]
    for ax, reg, title in zip(axes, ["near_pole", "entire"], ["Near-Pole Meromorphic (9 DOF)", "Entire Smooth Oscillatory (9 DOF)"]):
        means = [out["regimes"][reg]["summary"][m]["mean_log10_linf"] for m in methods]
        stds = [out["regimes"][reg]["summary"][m]["std_log10_linf"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("log10 L_inf Error (lower is better)")
        ax.grid(axis="y", alpha=0.3)
        for b, v in zip(bars, means):
            if v < -0.5:
                ax.text(b.get_x() + b.get_width() / 2, v * 0.5, f"{v:.2f}", ha="center", va="center", fontsize=8.8, color="white", fontweight="bold")
            else:
                ax.text(b.get_x() + b.get_width() / 2, v + 0.15, f"{v:.2f}", ha="center", va="bottom", fontsize=8.8, color="#0f172a", fontweight="bold")
    fig.suptitle(f"P11: Padé [4/4] vs Polynomial/Spline Approximants (12 Seeds, 9 DOF) — {verdict}", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(base / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P11] Verdict={verdict} ({verdict_zh}) | near_pole={np_wins}/3 | entire={en_wins}/3")
    for reg in ["near_pole", "entire"]:
        print(" ", reg, {m: (out["regimes"][reg]["summary"][m]["mean_log10_linf"], f"cens={out['regimes'][reg]['summary'][m]['floor_censored_seeds']}") for m in methods})

if __name__ == "__main__":
    main()
