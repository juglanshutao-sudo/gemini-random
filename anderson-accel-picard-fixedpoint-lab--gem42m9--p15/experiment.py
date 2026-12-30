import json, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201

def make_stiff_fixed_point_map(target_rho: float, seed: int, n: int = 250):
    # Genuinely stiff weakly-nonlinear map: g(x) = W x + 0.04 * sin(x) + b
    # Since |0.04 * cos(x)| <= 0.04, Jacobian J(x) = W + 0.04 * diag(cos(x)) stays truly near target_rho!
    rng = np.random.default_rng(seed)
    M = rng.standard_normal((n, n)) / np.sqrt(n)
    eigs = np.linalg.eigvals(M)
    max_abs = float(np.max(np.abs(eigs)))
    # Scale linear core so actual Jacobian spectral radius at x* is ~target_rho
    W = M * (target_rho / max_abs)
    b = rng.standard_normal(n) * 0.25
    def g(x: np.ndarray) -> np.ndarray:
        return W @ x + 0.04 * np.sin(x) + b
    # Verify actual Jacobian spectral radius near origin / approximate fixed point
    x_ref = np.linalg.solve(np.eye(n) - W, b)
    J_ref = W + np.diag(0.04 * np.cos(x_ref))
    actual_rho = float(np.max(np.abs(np.linalg.eigvals(J_ref))))
    return g, actual_rho

def solve_anderson(g, x0: np.ndarray, budget_ms: float, m: int = 5, beta: float = 1.0):
    t0 = time.perf_counter()
    x = x0.copy()
    dF = []
    dG = []
    gx_prev = None
    fx_prev = None
    iters = 0
    while (time.perf_counter() - t0) * 1000.0 < budget_ms:
        gx = g(x)
        fx = gx - x
        iters += 1
        if fx_prev is not None:
            dF.append(fx - fx_prev)
            dG.append(gx - gx_prev)
            if len(dF) > m:
                dF.pop(0)
                dG.pop(0)
            F_mat = np.column_stack(dF)
            G_mat = np.column_stack(dG)
            A = F_mat.T @ F_mat + 1e-10 * np.eye(F_mat.shape[1])
            rhs = F_mat.T @ fx
            try:
                gamma = np.linalg.solve(A, rhs)
            except np.linalg.LinAlgError:
                gamma = np.zeros(F_mat.shape[1])
            x_next = (gx - G_mat @ gamma) * beta + (1.0 - beta) * (x - (G_mat - F_mat) @ gamma)
        else:
            x_next = gx
        gx_prev, fx_prev = gx, fx
        x = x_next
    res = float(np.linalg.norm(g(x) - x))
    return res, iters

def solve_plain_picard(g, x0: np.ndarray, budget_ms: float):
    t0 = time.perf_counter()
    x = x0.copy()
    iters = 0
    while (time.perf_counter() - t0) * 1000.0 < budget_ms:
        x = g(x)
        iters += 1
    return float(np.linalg.norm(g(x) - x)), iters

def solve_damped_picard(g, x0: np.ndarray, budget_ms: float, omega: float = 0.7):
    t0 = time.perf_counter()
    x = x0.copy()
    iters = 0
    while (time.perf_counter() - t0) * 1000.0 < budget_ms:
        x = (1.0 - omega) * x + omega * g(x)
        iters += 1
    return float(np.linalg.norm(g(x) - x)), iters

def solve_diag_steffensen(g, x0: np.ndarray, budget_ms: float):
    t0 = time.perf_counter()
    x = x0.copy()
    iters = 0
    while (time.perf_counter() - t0) * 1000.0 < budget_ms:
        x1 = g(x)
        x2 = g(x1)
        denom = (x2 - 2.0 * x1 + x)
        step = np.where(np.abs(denom) > 1e-12, (x1 - x) ** 2 / denom, 0.0)
        cand = x - np.clip(step, -1.0, 1.0)
        x = cand if np.isfinite(cand).all() else x1
        iters += 1
    return float(np.linalg.norm(g(x) - x)), iters

def paired_t(a, b):
    d = np.asarray(a) - np.asarray(b)
    sd = float(np.std(d, ddof=1))
    t = float(np.mean(d) / (sd / np.sqrt(len(d)))) if sd > 1e-15 else 0.0
    return {"mean_diff": round(float(np.mean(d)), 5), "std_diff": round(sd, 5), "t_stat": round(t, 4)}

def run_self_test():
    g, rho = make_stiff_fixed_point_map(0.95, 101, n=80)
    assert 0.90 < rho < 0.995, f"Unexpected rho: {rho}"
    res, _ = solve_anderson(g, np.zeros(80), budget_ms=8.0)
    assert res < 1e-6, f"Anderson self-test failed: {res}"

def main():
    run_self_test()
    seeds = list(range(4201, 4213))
    solvers = {
        "Anderson_m5": solve_anderson,
        "Plain_Picard": solve_plain_picard,
        "Damped_Picard": solve_damped_picard,
        "Diag_Steffensen": solve_diag_steffensen,
    }
    regimes_cfg = {"stiff": (0.96, 4.0), "moderate": (0.82, 0.9)}
    out = {
        "experiment": "anderson_acceleration_vs_fixedpoint_v3_genuine_stiff_symmetric",
        "seeds": seeds,
        "n": 250,
        "t_crit_df11": T_CRIT_DF11,
        "regimes": {},
    }
    for reg, (target_rho, budget_ms) in regimes_cfg.items():
        log_res = {m: [] for m in solvers}
        iters_rec = {m: [] for m in solvers}
        censored = {m: 0 for m in solvers}
        actual_rhos = []
        for s in seeds:
            g, rho_act = make_stiff_fixed_point_map(target_rho, s, n=250)
            actual_rhos.append(rho_act)
            x0 = np.zeros(250, dtype=np.float64)
            for m, fn in solvers.items():
                r, it = fn(g, x0, budget_ms=budget_ms)
                iters_rec[m].append(it)
                if not np.isfinite(r) or r > 1e6:
                    r = 1e6
                if r <= 1e-14:
                    censored[m] += 1
                    r = 1e-14
                log_res[m].append(float(np.log10(r)))
        summary = {
            m: {
                "mean_log10_res": round(float(np.mean(log_res[m])), 4),
                "std_log10_res": round(float(np.std(log_res[m], ddof=1)), 4),
                "mean_iters": round(float(np.mean(iters_rec[m])), 1),
                "floor_censored_seeds": censored[m],
            }
            for m in solvers
        }
        tests = {b: paired_t(log_res["Anderson_m5"], log_res[b]) for b in solvers if b != "Anderson_m5"}
        out["regimes"][reg] = {
            "target_rho": target_rho,
            "mean_actual_jacobian_rho": round(float(np.mean(actual_rhos)), 4),
            "budget_ms": budget_ms,
            "summary": summary,
            "paired_t_anderson_minus_baseline": tests,
            "per_seed_log10_res": {m: [round(x, 5) for x in log_res[m]] for m in solvers},
        }

    s_tests = out["regimes"]["stiff"]["paired_t_anderson_minus_baseline"]
    m_tests = out["regimes"]["moderate"]["paired_t_anderson_minus_baseline"]
    s_wins = sum(1 for b in s_tests if s_tests[b]["t_stat"] < -T_CRIT_DF11)
    m_wins = sum(1 for b in m_tests if m_tests[b]["t_stat"] < -T_CRIT_DF11)
    if s_wins == 3 and m_wins == 3:
        verdict, verdict_zh = "SUPPORTED", "成立"
    elif s_wins == 3:
        verdict, verdict_zh = "CONDITIONALLY SUPPORTED", "有条件成立"
    elif s_wins >= 1 or m_wins >= 1:
        verdict, verdict_zh = "PARTIALLY SUPPORTED", "部分成立"
    else:
        verdict, verdict_zh = "FALSIFIED", "已否证"
    out["verdict"] = verdict
    out["verdict_zh"] = verdict_zh
    out["verdict_reason"] = (
        f"On genuinely stiff n=250 maps (verified actual Jacobian rho={out['regimes']['stiff']['mean_actual_jacobian_rho']}) "
        f"with symmetric equal wall-clock budget (no asymmetric early stopping), Anderson_m5 wins {s_wins}/3 baselines "
        f"in stiff (t={s_tests['Plain_Picard']['t_stat']} vs Plain, {s_tests['Damped_Picard']['t_stat']} vs Damped, "
        f"{s_tests['Diag_Steffensen']['t_stat']} vs Steffensen) and {m_wins}/3 in moderate."
    )

    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    methods = list(solvers.keys())
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    labels = ["Anderson\n(m=5)", "Plain\nPicard", "Damped\nPicard", "Diag\nSteffensen"]
    for ax, reg, title in zip(
        axes,
        ["stiff", "moderate"],
        [
            f"Stiff Map (actual ρ(J)≈{out['regimes']['stiff']['mean_actual_jacobian_rho']}, 4ms)",
            f"Moderate Map (actual ρ(J)≈{out['regimes']['moderate']['mean_actual_jacobian_rho']}, 0.9ms)",
        ],
    ):
        means = [out["regimes"][reg]["summary"][m]["mean_log10_res"] for m in methods]
        stds = [out["regimes"][reg]["summary"][m]["std_log10_res"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("log10 ||g(x)-x|| (lower is better)")
        ax.grid(axis="y", alpha=0.3)
        for b, v in zip(bars, means):
            if v < -0.5:
                ax.text(b.get_x() + b.get_width() / 2, v * 0.45, f"{v:.2f}", ha="center", va="center", fontsize=8.8, color="white", fontweight="bold")
            else:
                ax.text(b.get_x() + b.get_width() / 2, v + 0.35, f"{v:.2f}", ha="center", va="bottom", fontsize=8.8, color="#0f172a", fontweight="bold")
    fig.suptitle(f"P15 V3: Anderson Acceleration on Genuinely Stiff n=250 Maps (12 Seeds) — {verdict}", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(base / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P15 V3] Verdict={verdict} ({verdict_zh}) | stiff wins={s_wins}/3 | moderate wins={m_wins}/3")
    for reg in ["stiff", "moderate"]:
        print(" ", reg, f"rho={out['regimes'][reg]['mean_actual_jacobian_rho']}", {m: (out["regimes"][reg]["summary"][m]["mean_log10_res"], f"it={out['regimes'][reg]['summary'][m]['mean_iters']}", f"cens={out['regimes'][reg]['summary'][m]['floor_censored_seeds']}") for m in methods})
        print("   t:", {b: out["regimes"][reg]["paired_t_anderson_minus_baseline"][b]["t_stat"] for b in out["regimes"][reg]["paired_t_anderson_minus_baseline"]})

if __name__ == "__main__":
    main()
