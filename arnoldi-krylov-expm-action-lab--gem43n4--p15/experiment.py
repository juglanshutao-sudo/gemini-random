import json
from pathlib import Path
import numpy as np
from scipy.linalg import expm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201

class MatvecCounter:
    def __init__(self, A: np.ndarray):
        self.A = A
        self.matvecs = 0

    def mv(self, v: np.ndarray) -> np.ndarray:
        self.matvecs += 1
        return self.A @ v

def make_matrix(regime: str, seed: int, n: int = 80):
    rng = np.random.default_rng(seed)
    v = rng.standard_normal(n)
    v /= np.linalg.norm(v)
    if regime == "advection_dominated":
        # 1D nonsymmetric advection-diffusion operator scaled so ||tA||_2 in [9, 12]
        dx = 1.0 / (n + 1)
        nu = rng.uniform(0.002, 0.005)
        adv = rng.uniform(0.4, 0.8)
        A = np.zeros((n, n))
        for i in range(n):
            A[i, i] = -2.0 * nu / (dx * dx)
            if i > 0:
                A[i, i - 1] = nu / (dx * dx) + adv / (2 * dx)
            if i < n - 1:
                A[i, i + 1] = nu / (dx * dx) - adv / (2 * dx)
        norm_A = float(np.linalg.norm(A, 2))
        t = rng.uniform(9.0, 12.0) / norm_A
        return A, v, t
    else:
        # Skew-symmetric oscillatory operator (purely imaginary spectrum), ||tA||_2 in [5, 7]
        M = rng.standard_normal((n, n))
        A = M - M.T
        norm_A = float(np.linalg.norm(A, 2))
        t = rng.uniform(5.0, 7.0) / norm_A
        return A, v, t

def expm_arnoldi(mc: MatvecCounter, v: np.ndarray, t: float, budget: int = 16) -> np.ndarray:
    n = len(v)
    beta = float(np.linalg.norm(v))
    V = np.zeros((n, budget + 1))
    H = np.zeros((budget + 1, budget))
    V[:, 0] = v / beta
    m_eff = budget
    for j in range(budget):
        w = mc.mv(V[:, j])
        # Double Gram-Schmidt for orthogonality
        for _ in range(2):
            for i in range(j + 1):
                hij = float(np.dot(V[:, i], w))
                H[i, j] += hij
                w -= hij * V[:, i]
        h_next = float(np.linalg.norm(w))
        H[j + 1, j] = h_next
        if h_next < 1e-14:
            m_eff = j + 1
            break
        V[:, j + 1] = w / h_next
    e1 = np.zeros(m_eff)
    e1[0] = 1.0
    y = expm(t * H[:m_eff, :m_eff]) @ e1
    return beta * (V[:, :m_eff] @ y)

def expm_taylor(mc: MatvecCounter, v: np.ndarray, t: float, budget: int = 16) -> np.ndarray:
    res = v.copy()
    term = v.copy()
    for k in range(1, budget + 1):
        term = (t / k) * mc.mv(term)
        res = res + term
    return res

def expm_scaling_taylor_2x8(mc: MatvecCounter, v: np.ndarray, t: float, budget: int = 16) -> np.ndarray:
    # 2 substeps of degree-8 Taylor = 16 matvecs (genuinely distinct from 4-step RK4!)
    s = 2
    deg = budget // s
    dt = t / s
    cur = v.copy()
    for _ in range(s):
        nxt = cur.copy()
        term = cur.copy()
        for k in range(1, deg + 1):
            term = (dt / k) * mc.mv(term)
            nxt = nxt + term
        cur = nxt
    return cur

def expm_rk4(mc: MatvecCounter, v: np.ndarray, t: float, budget: int = 16) -> np.ndarray:
    # 4 RK4 steps = 16 matvecs (algebraically equivalent to 4 substeps of deg-4 Taylor on linear ODE)
    steps = budget // 4
    dt = t / steps
    y = v.copy()
    for _ in range(steps):
        k1 = mc.mv(y)
        k2 = mc.mv(y + 0.5 * dt * k1)
        k3 = mc.mv(y + 0.5 * dt * k2)
        k4 = mc.mv(y + dt * k3)
        y = y + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
    return y

def paired_t(a, b):
    d = np.asarray(a) - np.asarray(b)
    sd = float(np.std(d, ddof=1))
    t = float(np.mean(d) / (sd / np.sqrt(len(d)))) if sd > 1e-15 else 0.0
    return {"mean_diff": round(float(np.mean(d)), 5), "std_diff": round(sd, 5), "t_stat": round(t, 4)}

def run_self_test():
    A, v, t = make_matrix("skew_oscillatory", 77, n=40)
    exact = expm(t * A) @ v
    mc_a = MatvecCounter(A)
    approx_a = expm_arnoldi(mc_a, v, t, budget=16)
    assert mc_a.matvecs <= 16 and np.linalg.norm(approx_a - exact) / np.linalg.norm(exact) < 1e-4
    # Verify Scaling_Taylor_2x8 and RK4_Stepping are genuinely distinct baselines
    y_st = expm_scaling_taylor_2x8(MatvecCounter(A), v, t, budget=16)
    y_rk = expm_rk4(MatvecCounter(A), v, t, budget=16)
    assert float(np.linalg.norm(y_st - y_rk)) > 1e-4, "Scaling_Taylor_2x8 must be distinct from RK4_Stepping"

def main():
    run_self_test()
    seeds = list(range(4301, 4313))
    solvers = {
        "Arnoldi_Krylov": expm_arnoldi,
        "Scaling_Taylor_2x8": expm_scaling_taylor_2x8,
        "Direct_Taylor": expm_taylor,
        "RK4_Stepping": expm_rk4,
    }
    budget = 16
    out = {
        "experiment": "arnoldi_krylov_vs_expm_action_exact_matvec_parity",
        "seeds": seeds,
        "matrix_dim": 80,
        "matvec_budget": budget,
        "overhead_note": "Comparisons enforce <=16 matvec parity; Arnoldi incurs O(m^2*n + m^3) orthogonalization and small m x m expm(tH) overhead, which is negligible for large sparse n >> m.",
        "t_crit_df11": T_CRIT_DF11,
        "regimes": {},
    }
    for reg in ["advection_dominated", "skew_oscillatory"]:
        log_err = {m: [] for m in solvers}
        mv_counts = {m: [] for m in solvers}
        censored = {m: 0 for m in solvers}
        for s in seeds:
            A, v, t = make_matrix(reg, s, n=80)
            exact = expm(t * A) @ v
            enorm = float(np.linalg.norm(exact)) + 1e-15
            for m, fn in solvers.items():
                mc = MatvecCounter(A)
                approx = fn(mc, v, t, budget=budget)
                assert mc.matvecs <= budget
                mv_counts[m].append(mc.matvecs)
                e = float(np.linalg.norm(approx - exact) / enorm)
                if not np.isfinite(e) or e > 1e6:
                    e = 1e6
                if e <= 1e-14:
                    censored[m] += 1
                    e = 1e-14
                log_err[m].append(float(np.log10(e)))
        summary = {
            m: {
                "mean_matvecs": round(float(np.mean(mv_counts[m])), 2),
                "mean_log10_err": round(float(np.mean(log_err[m])), 4),
                "std_log10_err": round(float(np.std(log_err[m], ddof=1)), 4),
                "floor_censored_seeds": censored[m],
            }
            for m in solvers
        }
        tests = {b: paired_t(log_err["Arnoldi_Krylov"], log_err[b]) for b in solvers if b != "Arnoldi_Krylov"}
        out["regimes"][reg] = {
            "summary": summary,
            "paired_t_arnoldi_minus_baseline": tests,
            "per_seed_log10_err": {m: [round(x, 5) for x in log_err[m]] for m in solvers},
        }

    ad_t = out["regimes"]["advection_dominated"]["paired_t_arnoldi_minus_baseline"]
    sk_t = out["regimes"]["skew_oscillatory"]["paired_t_arnoldi_minus_baseline"]
    ad_wins = sum(1 for b in ad_t if ad_t[b]["t_stat"] < -T_CRIT_DF11)
    sk_wins = sum(1 for b in sk_t if sk_t[b]["t_stat"] < -T_CRIT_DF11)
    if ad_wins == 3 and sk_wins == 3:
        verdict, verdict_zh = "SUPPORTED", "成立"
    elif ad_wins == 3 or sk_wins == 3:
        verdict, verdict_zh = "CONDITIONALLY SUPPORTED", "有条件成立"
    elif ad_wins >= 1 or sk_wins >= 1:
        verdict, verdict_zh = "PARTIALLY SUPPORTED", "部分成立"
    else:
        verdict, verdict_zh = "FALSIFIED", "已否证"
    out["verdict"] = verdict
    out["verdict_zh"] = verdict_zh
    out["verdict_reason"] = (
        f"Under <=16-matvec parity (n=80; noting Arnoldi orthogonalization/expm(tH) overhead pays off primarily for large sparse n >> m), "
        f"Arnoldi Krylov wins {ad_wins}/3 distinct baselines on advection-dominated operators and {sk_wins}/3 on skew-symmetric oscillatory operators."
    )

    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    methods = list(solvers.keys())
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    labels = ["Arnoldi\nKrylov (16)", "Scaling\nTaylor (2x8)", "Direct\nTaylor (16)", "RK4\n(4 steps)"]
    for ax, reg, title in zip(axes, ["advection_dominated", "skew_oscillatory"], ["Advection-Dominated (16 matvecs)", "Skew-Symmetric Oscillatory (16 matvecs)"]):
        means = [out["regimes"][reg]["summary"][m]["mean_log10_err"] for m in methods]
        stds = [out["regimes"][reg]["summary"][m]["std_log10_err"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("log10 Relative Error (lower is better)")
        ax.grid(axis="y", alpha=0.3)
        for b, v in zip(bars, means):
            if v < -0.5:
                ax.text(b.get_x() + b.get_width() / 2, v * 0.5, f"{v:.2f}", ha="center", va="center", fontsize=8.8, color="white", fontweight="bold")
            else:
                ax.text(b.get_x() + b.get_width() / 2, v + 0.15, f"{v:.2f}", ha="center", va="bottom", fontsize=8.8, color="#0f172a", fontweight="bold")
    fig.suptitle(f"P15: Arnoldi Krylov exp(tA)v vs Distinct Taylor & RK4 Baselines (12 Seeds) — {verdict}", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(base / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P15] Verdict={verdict} ({verdict_zh}) | adv_dom={ad_wins}/3 | skew={sk_wins}/3")
    for reg in ["advection_dominated", "skew_oscillatory"]:
        print(" ", reg, {m: (out["regimes"][reg]["summary"][m]["mean_log10_err"], f"mv={out['regimes'][reg]['summary'][m]['mean_matvecs']}", f"cens={out['regimes'][reg]['summary'][m]['floor_censored_seeds']}") for m in methods})

if __name__ == "__main__":
    main()
