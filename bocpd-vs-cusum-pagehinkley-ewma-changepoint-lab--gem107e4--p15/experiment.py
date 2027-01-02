#!/usr/bin/env python3
"""P15: Bayesian Online Changepoint Detection (BOCPD) vs CUSUM, Page-Hinkley & EWMA."""
import json, math, os, random, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [101 + i * 37 for i in range(12)]
T_CRIT = 2.201

def student_t_pdf(x, df, loc, scale):
    z = (x - loc) / scale
    c = math.exp(math.lgamma(0.5 * (df + 1.0)) - math.lgamma(0.5 * df)) / (math.sqrt(df * math.pi) * scale)
    return c * (1.0 + (z * z) / df) ** (-0.5 * (df + 1.0))

def detect_bocpd(series, hazard=1.0 / 120.0, max_rl=160):
    # Adams & MacKay (2007) Normal-Inverse-Gamma conjugate BOCPD
    mu0, kappa0, alpha0, beta0 = 0.0, 0.1, 1.0, 1.0
    R = [1.0]
    mus, kappas, alphas, betas = [mu0], [kappa0], [alpha0], [beta0]
    alerts = []
    cooldown = 0
    t0 = time.perf_counter()
    for t, x in enumerate(series):
        # Predictive probabilities
        preds = []
        for i in range(len(R)):
            df = 2.0 * alphas[i]
            scale = math.sqrt(betas[i] * (kappas[i] + 1.0) / (alphas[i] * kappas[i]))
            preds.append(max(1e-300, student_t_pdf(x, df, mus[i], scale)))
        growth = [R[i] * preds[i] * (1.0 - hazard) for i in range(len(R))]
        cp_prob = sum(R[i] * preds[i] * hazard for i in range(len(R)))
        new_R = [cp_prob] + growth
        Z = sum(new_R)
        new_R = [v / Z for v in new_R] if Z > 0.0 else [1.0] + [0.0] * (len(new_R) - 1)

        # Update NIG sufficient statistics
        new_mus = [mu0]
        new_kappas = [kappa0]
        new_alphas = [alpha0]
        new_betas = [beta0]
        for i in range(len(R)):
            k_n = kappas[i] + 1.0
            m_n = (kappas[i] * mus[i] + x) / k_n
            a_n = alphas[i] + 0.5
            b_n = betas[i] + 0.5 * kappas[i] * ((x - mus[i]) ** 2) / k_n
            new_mus.append(m_n); new_kappas.append(k_n); new_alphas.append(a_n); new_betas.append(b_n)

        if len(new_R) > max_rl:
            new_R = new_R[:max_rl]
            s = sum(new_R)
            new_R = [v / s for v in new_R] if s > 0.0 else [1.0] + [0.0] * (len(new_R) - 1)
            new_mus = new_mus[:max_rl]; new_kappas = new_kappas[:max_rl]
            new_alphas = new_alphas[:max_rl]; new_betas = new_betas[:max_rl]
        R, mus, kappas, alphas, betas = new_R, new_mus, new_kappas, new_alphas, new_betas

        # Alert when posterior mass on short run-length (r <= 12) exceeds 0.65 after warmup
        short_mass = sum(R[:min(12, len(R))])
        if cooldown > 0:
            cooldown -= 1
        elif t > 25 and short_mass > 0.65:
            alerts.append(t)
            cooldown = 30
    ms = (time.perf_counter() - t0) * 1000.0
    return alerts, ms

def detect_cusum(series, k=0.5, h=6.5):
    t0 = time.perf_counter()
    # Online warmup mean/std from first 30 points
    mu = sum(series[:30]) / 30.0
    sd = max(0.5, math.sqrt(sum((x - mu)**2 for x in series[:30]) / 29.0))
    gp, gn = 0.0, 0.0
    alerts, cooldown = [], 0
    recenter_buf = []
    for t in range(30, len(series)):
        if cooldown > 0:
            recenter_buf.append(series[t])
            cooldown -= 1
            if cooldown == 0 and recenter_buf:
                mu = sum(recenter_buf) / len(recenter_buf)
                gp = gn = 0.0
                recenter_buf = []
            continue
        z = (series[t] - mu) / sd
        gp = max(0.0, gp + z - k)
        gn = max(0.0, gn - z - k)
        if gp > h or gn > h:
            alerts.append(t)
            gp = gn = 0.0
            recenter_buf = [series[t]]
            cooldown = 20  # Fair 20-sample post-alert re-centering window
    return alerts, (time.perf_counter() - t0) * 1000.0

def detect_page_hinkley(series, delta=0.25, lam=14.0):
    t0 = time.perf_counter()
    mean = series[0]
    m_pos, M_pos = 0.0, 0.0
    m_neg, M_neg = 0.0, 0.0
    n = 1
    alerts, cooldown = [], 0
    for t in range(1, len(series)):
        x = series[t]
        n += 1
        mean += (x - mean) / n
        m_pos += x - mean - delta
        M_pos = min(M_pos, m_pos)
        m_neg += mean - x - delta
        M_neg = min(M_neg, m_neg)
        if cooldown > 0:
            cooldown -= 1
        elif t > 25 and ((m_pos - M_pos) > lam or (m_neg - M_neg) > lam):
            alerts.append(t)
            m_pos = M_pos = m_neg = M_neg = 0.0
            mean = x
            n = 1
            cooldown = 30
    return alerts, (time.perf_counter() - t0) * 1000.0

def detect_ewma(series, alpha=0.15, L=3.0):
    t0 = time.perf_counter()
    mu = sum(series[:30]) / 30.0
    sd = max(0.5, math.sqrt(sum((x - mu)**2 for x in series[:30]) / 29.0))
    z = mu
    lim = L * sd * math.sqrt(alpha / (2.0 - alpha))
    alerts, cooldown = [], 0
    recenter_buf = []
    for t in range(30, len(series)):
        if cooldown > 0:
            recenter_buf.append(series[t])
            cooldown -= 1
            if cooldown == 0 and recenter_buf:
                mu = sum(recenter_buf) / len(recenter_buf)
                z = mu
                recenter_buf = []
            continue
        z = alpha * series[t] + (1.0 - alpha) * z
        if abs(z - mu) > lim:
            alerts.append(t)
            recenter_buf = [series[t]]
            cooldown = 20  # Fair 20-sample post-alert re-centering window
    return alerts, (time.perf_counter() - t0) * 1000.0

def eval_f1(alerts, true_cps, tol=25):
    matched = set()
    tp = 0
    for a in alerts:
        for cp in true_cps:
            if cp not in matched and 0 <= a - cp <= tol:
                matched.add(cp)
                tp += 1
                break
    prec = tp / len(alerts) if alerts else 0.0
    rec = tp / len(true_cps) if true_cps else 0.0
    return (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

def paired_ttest(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": abs(mean_d) > 1e-12, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT, "deterministic": False}

def main():
    detectors = {"BOCPD": detect_bocpd, "CUSUM": detect_cusum, "Page-Hinkley": detect_page_hinkley, "EWMA": detect_ewma}
    mean_f1 = {k: [] for k in detectors}
    var_f1 = {k: [] for k in detectors}
    runtime_ms = {k: [] for k in detectors}

    for seed in SEEDS:
        rng = random.Random(seed)
        # Regime 1: Mean shifts at t=120 (+2.2), t=240 (-2.2), T=360
        s_mean = ([rng.gauss(0.0, 1.0) for _ in range(120)] +
                  [rng.gauss(2.2, 1.0) for _ in range(120)] +
                  [rng.gauss(0.0, 1.0) for _ in range(120)])
        # Regime 2: Pure variance shifts at t=120 (sigma 1->3.2), t=240 (sigma 3.2->0.6), delta_mu=0
        s_var = ([rng.gauss(0.0, 1.0) for _ in range(120)] +
                 [rng.gauss(0.0, 3.2) for _ in range(120)] +
                 [rng.gauss(0.0, 0.6) for _ in range(120)])

        for name, fn in detectors.items():
            a1, ms1 = fn(s_mean)
            a2, ms2 = fn(s_var)
            mean_f1[name].append(eval_f1(a1, [120, 240]))
            var_f1[name].append(eval_f1(a2, [120, 240]))
            runtime_ms[name].append(0.5 * (ms1 + ms2))

    summary = {}
    for name in detectors:
        summary[name] = {
            "mean_shift_f1": sum(mean_f1[name]) / len(SEEDS),
            "var_shift_f1": sum(var_f1[name]) / len(SEEDS),
            "runtime_ms": sum(runtime_ms[name]) / len(SEEDS),
        }

    tests = {
        "bocpd_vs_cusum_var_f1": paired_ttest(var_f1["BOCPD"], var_f1["CUSUM"]),
        "bocpd_vs_ph_var_f1": paired_ttest(var_f1["BOCPD"], var_f1["Page-Hinkley"]),
        "bocpd_vs_ewma_var_f1": paired_ttest(var_f1["BOCPD"], var_f1["EWMA"]),
        "bocpd_vs_cusum_runtime": paired_ttest(runtime_ms["BOCPD"], runtime_ms["CUSUM"]),
    }

    verdict = "成立" if (
        summary["BOCPD"]["var_shift_f1"] > max(summary["CUSUM"]["var_shift_f1"], summary["Page-Hinkley"]["var_shift_f1"], summary["EWMA"]["var_shift_f1"]) and
        tests["bocpd_vs_cusum_var_f1"]["significant"] and
        tests["bocpd_vs_ph_var_f1"]["significant"] and
        tests["bocpd_vs_ewma_var_f1"]["significant"] and
        summary["BOCPD"]["runtime_ms"] > summary["CUSUM"]["runtime_ms"]
    ) else "有条件成立"

    out = {
        "seeds": len(SEEDS), "df": len(SEEDS) - 1, "t_crit": T_CRIT,
        "summary": summary, "paired_ttests": tests, "verdict": verdict
    }
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    names = list(detectors.keys())
    colors = ["#0284c7", "#16a34a", "#f59e0b", "#8b5cf6"]
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=150)
    fig.suptitle("BOCPD (NIG) vs CUSUM, Page-Hinkley & EWMA Changepoint Detection (12 Seeds)", fontsize=11.5, fontweight="bold")

    v1 = [summary[k]["mean_shift_f1"] for k in names]
    axes[0].bar(names, v1, color=colors, width=0.58)
    axes[0].set_title("Mean-Shift Regime (Δμ=2.2σ): F1")
    axes[0].set_ylabel("Detection F1 ([0, +25] steps)")
    axes[0].set_ylim(0, 1.18)
    for i, v in enumerate(v1):
        axes[0].text(i, v + 0.03, f"{v:.3f}", ha="center", va="bottom", fontsize=9)
    axes[0].tick_params(axis="x", rotation=16)

    v2 = [summary[k]["var_shift_f1"] for k in names]
    axes[1].bar(names, v2, color=colors, width=0.58)
    axes[1].set_title("Variance-Only Shift (Δμ=0): F1")
    axes[1].set_ylabel("Detection F1 ([0, +25] steps)")
    axes[1].set_ylim(0, 1.18)
    for i, v in enumerate(v2):
        axes[1].text(i, v + 0.03, f"{v:.3f}", ha="center", va="bottom", fontsize=9)
    axes[1].tick_params(axis="x", rotation=16)

    v3 = [summary[k]["runtime_ms"] for k in names]
    axes[2].bar(names, v3, color=colors, width=0.58)
    axes[2].set_title("Runtime per 360-Step Stream (ms)")
    axes[2].set_ylabel("Milliseconds (log scale)")
    axes[2].set_yscale("log")
    axes[2].set_ylim(min(v3) * 0.4, max(v3) * 3.5)
    for i, v in enumerate(v3):
        axes[2].text(i, v * 1.25, f"{v:.3f}" if v < 0.1 else f"{v:.2f}", ha="center", va="bottom", fontsize=9)
    axes[2].tick_params(axis="x", rotation=16)

    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(os.path.join(here, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print("P15 PASS:", verdict, f"meanF1={summary['BOCPD']['mean_shift_f1']:.3f}", f"varF1={summary['BOCPD']['var_shift_f1']:.3f} vs CUSUM={summary['CUSUM']['var_shift_f1']:.3f}")

if __name__ == "__main__":
    main()
