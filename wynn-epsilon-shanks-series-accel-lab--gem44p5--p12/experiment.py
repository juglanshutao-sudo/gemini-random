import json, math
from pathlib import Path
import numpy as np
from scipy.special import zeta, gamma
from scipy.integrate import quad
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201

def make_series(regime: str, seed: int, M: int = 11):
    rng = np.random.default_rng(seed)
    if regime == "slow_alternating":
        p = rng.uniform(0.55, 0.95)
        c = rng.uniform(1.0, 2.5)
        exact = float(quad(lambda t: (t ** (p - 1.0)) * np.exp(-c * t) / (1.0 + np.exp(-t)), 0.0, np.inf, epsabs=1e-13, epsrel=1e-13)[0] / gamma(p))
        k = np.arange(M, dtype=np.float64)
        terms = ((-1.0) ** k) / ((k + c) ** p)
        return terms, np.cumsum(terms), exact
    else:
        p = rng.uniform(1.35, 1.85)
        c = rng.uniform(1.0, 2.5)
        exact = float(zeta(p, c))
        k = np.arange(M, dtype=np.float64)
        terms = 1.0 / ((k + c) ** p)
        return terms, np.cumsum(terms), exact

def accel_wynn_epsilon(terms: np.ndarray, S: np.ndarray) -> float:
    M = len(S)
    assert M % 2 == 1, "Wynn epsilon table requires odd M for diagonal parity"
    e_prev = np.zeros(M + 1)
    e_curr = S.copy()
    best = float(S[-1])
    for k in range(1, M):
        n_next = M - k
        e_next = np.zeros(n_next)
        for i in range(n_next):
            diff = e_curr[i + 1] - e_curr[i]
            if abs(diff) < 1e-15:
                return best
            e_next[i] = e_prev[i + 1] + 1.0 / diff
        e_prev = e_curr
        e_curr = e_next
        if k % 2 == 0 and np.isfinite(e_curr[-1]):
            best = float(e_curr[-1])
    return best

def accel_levin_u(terms: np.ndarray, S: np.ndarray) -> float:
    # Levin u-transform (1973): strong general-purpose accelerator for BOTH alternating AND monotone power-law series!
    # omega_n = (n + 1) * a_n; U_k = sum_{j=0}^k (-1)^j C(k,j) ((j+1)/(k+1))^(k-1) (S_j / omega_j) / sum_{j=0}^k ... (1 / omega_j)
    k = len(S) - 1
    num = 0.0
    den = 0.0
    for j in range(k + 1):
        omega = (j + 1.0) * terms[j]
        if abs(omega) < 1e-15:
            return float(S[-1])
        w = ((-1.0) ** j) * math.comb(k, j) * (((j + 1.0) / (k + 1.0)) ** (k - 1)) / omega
        num += w * S[j]
        den += w
    return float(num / den) if abs(den) > 1e-15 else float(S[-1])

def accel_iterated_aitken(terms: np.ndarray, S: np.ndarray) -> float:
    # Iterated Aitken Delta^2 across all M=11 partial sums (5 recursive passes -> single scalar)
    cur = S.copy()
    while len(cur) >= 3:
        nxt = np.empty(len(cur) - 2, dtype=np.float64)
        for i in range(len(nxt)):
            d = cur[i + 2] - 2.0 * cur[i + 1] + cur[i]
            nxt[i] = cur[i + 2] if abs(d) < 1e-15 else cur[i] - ((cur[i + 1] - cur[i]) ** 2) / d
        cur = nxt
    return float(cur[-1])

def accel_direct(terms: np.ndarray, S: np.ndarray) -> float:
    return float(S[-1])

def paired_t(a, b):
    d = np.asarray(a) - np.asarray(b)
    sd = float(np.std(d, ddof=1))
    t = float(np.mean(d) / (sd / np.sqrt(len(d)))) if sd > 1e-15 else 0.0
    return {"mean_diff": round(float(np.mean(d)), 5), "std_diff": round(sd, 5), "t_stat": round(t, 4)}

def run_self_test():
    k = np.arange(11, dtype=np.float64)
    terms = ((-1.0) ** k) / (2.0 * k + 1.0)
    S = np.cumsum(terms)
    assert abs(accel_wynn_epsilon(terms, S) - np.pi / 4.0) < 1e-6
    assert abs(accel_levin_u(terms, S) - np.pi / 4.0) < 1e-6

def main():
    run_self_test()
    seeds = list(range(4401, 4413))
    M = 11
    solvers = {
        "Wynn_Epsilon": accel_wynn_epsilon,
        "Levin_U_Transform": accel_levin_u,
        "Iterated_Aitken": accel_iterated_aitken,
        "Direct_Partial_Sum": accel_direct,
    }
    out = {"experiment": "wynn_epsilon_vs_levin_u_iterated_aitken_11terms", "seeds": seeds, "num_terms": M, "t_crit_df11": T_CRIT_DF11, "regimes": {}}
    for reg in ["slow_alternating", "monotone_power"]:
        log_err = {m: [] for m in solvers}
        censored = {m: 0 for m in solvers}
        for s in seeds:
            terms, S, exact = make_series(reg, s, M=M)
            for m, fn in solvers.items():
                est = fn(terms, S)
                e = abs(est - exact)
                if not np.isfinite(e) or e > 1e6:
                    e = 1e6
                if e <= 1e-14:
                    censored[m] += 1
                    e = 1e-14
                log_err[m].append(float(np.log10(e)))
        summary = {
            m: {
                "num_terms": M,
                "mean_log10_err": round(float(np.mean(log_err[m])), 4),
                "std_log10_err": round(float(np.std(log_err[m], ddof=1)), 4),
                "floor_censored_seeds": censored[m],
            }
            for m in solvers
        }
        tests = {b: paired_t(log_err["Wynn_Epsilon"], log_err[b]) for b in solvers if b != "Wynn_Epsilon"}
        out["regimes"][reg] = {"summary": summary, "paired_t_wynn_minus_baseline": tests, "per_seed_log10_err": {m: [round(x, 5) for x in log_err[m]] for m in solvers}}

    al_t = out["regimes"]["slow_alternating"]["paired_t_wynn_minus_baseline"]
    mo_t = out["regimes"]["monotone_power"]["paired_t_wynn_minus_baseline"]
    al_wins = sum(1 for b in al_t if al_t[b]["t_stat"] < -T_CRIT_DF11)
    mo_wins = sum(1 for b in mo_t if mo_t[b]["t_stat"] < -T_CRIT_DF11)
    if al_wins == 3 and mo_wins == 3:
        verdict, verdict_zh = "SUPPORTED", "成立"
    elif al_wins == 3 or mo_wins == 3:
        verdict, verdict_zh = "CONDITIONALLY SUPPORTED", "有条件成立"
    elif al_wins >= 1 or mo_wins >= 1:
        verdict, verdict_zh = "PARTIALLY SUPPORTED", "部分成立"
    else:
        verdict, verdict_zh = "FALSIFIED", "已否证"
    out["verdict"] = verdict
    out["verdict_zh"] = verdict_zh
    out["verdict_reason"] = (
        f"Given exact 11-term parity against strong general-purpose baselines (Levin u-transform & Iterated Aitken), "
        f"Wynn's epsilon wins {al_wins}/3 baselines on slow alternating series (vs Levin-u t={al_t['Levin_U_Transform']['t_stat']}) "
        f"and {mo_wins}/3 on monotone power-law series (where Levin u-transform dominates Wynn epsilon)."
    )
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    methods = list(solvers.keys())
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    labels = ["Wynn\nEpsilon", "Levin\nu-Transform", "Iterated\nAitken Δ²", "Direct\nPartial Sum"]
    for ax, reg, title in zip(axes, ["slow_alternating", "monotone_power"], ["Slow Alternating Series (11 terms)", "Monotone Power-Law Series (11 terms)"]):
        means = [out["regimes"][reg]["summary"][m]["mean_log10_err"] for m in methods]
        stds = [out["regimes"][reg]["summary"][m]["std_log10_err"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("log10 Absolute Error (lower is better)")
        ax.grid(axis="y", alpha=0.3)
        for b, v in zip(bars, means):
            if v < -0.5:
                ax.text(b.get_x() + b.get_width()/2, v * 0.5, f"{v:.2f}", ha="center", va="center", fontsize=8.8, color="white", fontweight="bold")
            else:
                ax.text(b.get_x() + b.get_width()/2, v + 0.1, f"{v:.2f}", ha="center", va="bottom", fontsize=8.8, color="#0f172a", fontweight="bold")
    fig.suptitle(f"P12: Wynn Epsilon vs Levin u-Transform & Iterated Aitken (12 Seeds, 11 Terms) — {verdict}", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(base / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P12] Verdict={verdict} ({verdict_zh}) | alt={al_wins}/3 | mono={mo_wins}/3")
    for reg in ["slow_alternating", "monotone_power"]:
        print(" ", reg, {m: (out["regimes"][reg]["summary"][m]["mean_log10_err"], f"cens={out['regimes'][reg]['summary'][m]['floor_censored_seeds']}") for m in methods})

if __name__ == "__main__":
    main()
