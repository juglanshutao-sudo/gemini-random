import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201

class NlsqProblem:
    def __init__(self, t, y):
        self.t = t
        self.y = y
        self.jac_evals = 0
        self.res_evals = 0

    def residual(self, p: np.ndarray) -> np.ndarray:
        self.res_evals += 1
        a1, l1, a2, l2 = p
        e1 = np.exp(-np.clip(l1 * self.t, -30.0, 30.0))
        e2 = np.exp(-np.clip(l2 * self.t, -30.0, 30.0))
        return a1 * e1 + a2 * e2 - self.y

    def res_and_jac(self, p: np.ndarray):
        self.jac_evals += 1
        self.res_evals += 1
        a1, l1, a2, l2 = p
        e1 = np.exp(-np.clip(l1 * self.t, -30.0, 30.0))
        e2 = np.exp(-np.clip(l2 * self.t, -30.0, 30.0))
        r = a1 * e1 + a2 * e2 - self.y
        J = np.column_stack([e1, -a1 * self.t * e1, e2, -a2 * self.t * e2])
        return r, J

def make_problem(regime: str, seed: int):
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 4.0, 45)
    if regime == "ill_conditioned":
        # Nearly collinear exponentials (close decay rates) with poor initial guess -> high cond(J(p0))
        a1_t, a2_t = rng.uniform(1.2, 2.0), rng.uniform(1.2, 2.0)
        l1_t = rng.uniform(0.85, 1.05)
        l2_t = l1_t + rng.uniform(0.08, 0.16)
        y = a1_t * np.exp(-l1_t * t) + a2_t * np.exp(-l2_t * t)
        p0 = np.array([a1_t * 0.55, l1_t * 0.65, a2_t * 1.6, l1_t * 0.72])
    else:
        # Well-separated decay scales -> genuinely low cond(J(p0))
        a1_t, a2_t = rng.uniform(1.2, 2.0), rng.uniform(1.2, 2.0)
        l1_t = rng.uniform(0.25, 0.42)
        l2_t = rng.uniform(2.2, 3.0)
        y = a1_t * np.exp(-l1_t * t) + a2_t * np.exp(-l2_t * t)
        p0 = np.array([a1_t * 0.72, l1_t * 1.35, a2_t * 1.28, l2_t * 0.78])
    return t, y, p0

def solve_lm(prob: NlsqProblem, p0: np.ndarray, jac_budget: int = 10):
    p = p0.copy()
    lam = 1e-4
    for _ in range(jac_budget):
        r, J = prob.res_and_jac(p)
        cost = 0.5 * float(np.dot(r, r))
        JTJ = J.T @ J
        g = J.T @ r
        diag = np.diag(np.maximum(np.diag(JTJ), 1e-6))
        try:
            step = -np.linalg.solve(JTJ + lam * diag, g)
        except np.linalg.LinAlgError:
            lam *= 10.0
            continue
        p_new = p + step
        r_new = prob.residual(p_new)
        if 0.5 * float(np.dot(r_new, r_new)) < cost:
            p = p_new
            lam = max(lam * 0.25, 1e-8)
        else:
            lam = min(lam * 6.0, 1e6)
    return float(np.linalg.norm(prob.residual(p)))

def solve_pure_gn(prob: NlsqProblem, p0: np.ndarray, jac_budget: int = 10):
    p = p0.copy()
    for _ in range(jac_budget):
        r, J = prob.res_and_jac(p)
        JTJ = J.T @ J + 1e-12 * np.eye(4)
        g = J.T @ r
        try:
            step = -np.linalg.solve(JTJ, g)
        except np.linalg.LinAlgError:
            break
        p_cand = p + np.clip(step, -10.0, 10.0)
        if np.all(np.isfinite(p_cand)):
            p = p_cand
    return float(np.linalg.norm(prob.residual(p)))

def solve_damped_gn(prob: NlsqProblem, p0: np.ndarray, jac_budget: int = 10):
    p = p0.copy()
    for _ in range(jac_budget):
        r, J = prob.res_and_jac(p)
        cost = 0.5 * float(np.dot(r, r))
        JTJ = J.T @ J + 1e-6 * np.eye(4)
        g = J.T @ r
        try:
            step = -np.linalg.solve(JTJ, g)
        except np.linalg.LinAlgError:
            break
        alpha = 1.0
        for _ in range(6):
            r_new = prob.residual(p + alpha * step)
            if 0.5 * float(np.dot(r_new, r_new)) < cost:
                p = p + alpha * step
                break
            alpha *= 0.5
    return float(np.linalg.norm(prob.residual(p)))

def solve_gd(prob: NlsqProblem, p0: np.ndarray, jac_budget: int = 10):
    p = p0.copy()
    for _ in range(jac_budget):
        r, J = prob.res_and_jac(p)
        cost = 0.5 * float(np.dot(r, r))
        g = J.T @ r
        gnorm = float(np.linalg.norm(g))
        if gnorm < 1e-12:
            break
        alpha = 1.0 / (gnorm + 1.0)
        for _ in range(6):
            r_new = prob.residual(p - alpha * g)
            if 0.5 * float(np.dot(r_new, r_new)) < cost:
                p = p - alpha * g
                break
            alpha *= 0.5
    return float(np.linalg.norm(prob.residual(p)))

def paired_t(a, b):
    d = np.asarray(a) - np.asarray(b)
    sd = float(np.std(d, ddof=1))
    t = float(np.mean(d) / (sd / np.sqrt(len(d)))) if sd > 1e-15 else 0.0
    return {"mean_diff": round(float(np.mean(d)), 5), "std_diff": round(sd, 5), "t_stat": round(t, 4)}

def run_self_test():
    t, y, p0 = make_problem("well_conditioned", 77)
    prob = NlsqProblem(t, y)
    res = solve_lm(prob, p0, jac_budget=10)
    assert prob.jac_evals == 10 and res < 1e-3, f"LM self-test failed: {res}"
    # Verify conditioning separation between regimes
    t_ill, y_ill, p0_ill = make_problem("ill_conditioned", 4301)
    t_wc, y_wc, p0_wc = make_problem("well_conditioned", 4301)
    _, J_ill = NlsqProblem(t_ill, y_ill).res_and_jac(p0_ill)
    _, J_wc = NlsqProblem(t_wc, y_wc).res_and_jac(p0_wc)
    assert np.linalg.cond(J_ill) > 5.0 * np.linalg.cond(J_wc), "Ill-conditioned regime must have strictly higher cond(J(p0))"

def main():
    run_self_test()
    seeds = list(range(4301, 4313))
    solvers = {
        "Levenberg_Marquardt": solve_lm,
        "Pure_Gauss_Newton": solve_pure_gn,
        "Damped_Gauss_Newton": solve_damped_gn,
        "Gradient_Descent": solve_gd,
    }
    budgets = {"ill_conditioned": 10, "well_conditioned": 3}
    out = {"experiment": "levmar_vs_gauss_newton_exact_jac_budget", "seeds": seeds, "t_crit_df11": T_CRIT_DF11, "regimes": {}}
    for reg, jb in budgets.items():
        log_res = {m: [] for m in solvers}
        res_eval_counts = {m: [] for m in solvers}
        censored = {m: 0 for m in solvers}
        conds = []
        for s in seeds:
            t, y, p0 = make_problem(reg, s)
            _, J0 = NlsqProblem(t, y).res_and_jac(p0)
            conds.append(float(np.linalg.cond(J0)))
            for m, fn in solvers.items():
                prob = NlsqProblem(t, y)
                r = fn(prob, p0, jac_budget=jb)
                assert prob.jac_evals <= jb
                res_eval_counts[m].append(prob.res_evals)
                if not np.isfinite(r) or r > 1e4:
                    r = 1e4
                if r <= 1e-12:
                    censored[m] += 1
                    r = 1e-12
                log_res[m].append(float(np.log10(r)))
        summary = {
            m: {
                "jac_budget": jb,
                "mean_res_evals": round(float(np.mean(res_eval_counts[m])), 2),
                "mean_log10_res": round(float(np.mean(log_res[m])), 4),
                "std_log10_res": round(float(np.std(log_res[m], ddof=1)), 4),
                "floor_censored_seeds": censored[m],
            }
            for m in solvers
        }
        tests = {b: paired_t(log_res["Levenberg_Marquardt"], log_res[b]) for b in solvers if b != "Levenberg_Marquardt"}
        out["regimes"][reg] = {
            "jac_budget": jb,
            "median_cond_J_p0": round(float(np.median(conds)), 2),
            "summary": summary,
            "paired_t_lm_minus_baseline": tests,
            "per_seed_log10_res": {m: [round(x, 5) for x in log_res[m]] for m in solvers},
        }

    ill_t = out["regimes"]["ill_conditioned"]["paired_t_lm_minus_baseline"]
    wc_t = out["regimes"]["well_conditioned"]["paired_t_lm_minus_baseline"]
    ill_wins = sum(1 for b in ill_t if ill_t[b]["t_stat"] < -T_CRIT_DF11)
    wc_wins = sum(1 for b in wc_t if wc_t[b]["t_stat"] < -T_CRIT_DF11)
    if ill_wins == 3 and wc_wins == 3:
        verdict, verdict_zh = "SUPPORTED", "成立"
    elif ill_wins == 3:
        verdict, verdict_zh = "CONDITIONALLY SUPPORTED", "有条件成立"
    elif ill_wins >= 1 or wc_wins >= 1:
        verdict, verdict_zh = "PARTIALLY SUPPORTED", "部分成立"
    else:
        verdict, verdict_zh = "FALSIFIED", "已否证"
    out["verdict"] = verdict
    out["verdict_zh"] = verdict_zh
    out["verdict_reason"] = (
        f"Under exact Jacobian-evaluation parity (10 ill-conditioned with median cond(J0)={out['regimes']['ill_conditioned']['median_cond_J_p0']}, "
        f"3 well-conditioned with median cond(J0)={out['regimes']['well_conditioned']['median_cond_J_p0']}; residual evals also tracked), "
        f"Levenberg-Marquardt wins {ill_wins}/3 baselines on ill-conditioned fits and {wc_wins}/3 on well-conditioned fits."
    )

    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    methods = list(solvers.keys())
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    labels = ["Levenberg-\nMarquardt", "Pure\nGauss-Newton", "Damped\nGauss-Newton", "Gradient\nDescent"]
    for ax, reg, title in zip(axes, ["ill_conditioned", "well_conditioned"], [f"Ill-Conditioned (10 Jac, med κ={out['regimes']['ill_conditioned']['median_cond_J_p0']:.0f})", f"Well-Conditioned (3 Jac, med κ={out['regimes']['well_conditioned']['median_cond_J_p0']:.0f})"]):
        means = [out["regimes"][reg]["summary"][m]["mean_log10_res"] for m in methods]
        stds = [out["regimes"][reg]["summary"][m]["std_log10_res"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.9)
        ax.set_title(title, fontsize=10.2, fontweight="bold")
        ax.set_ylabel("log10 Residual Norm (lower is better)")
        ax.grid(axis="y", alpha=0.3)
        for b, v in zip(bars, means):
            if v < -0.5:
                ax.text(b.get_x() + b.get_width() / 2, v * 0.5, f"{v:.2f}", ha="center", va="center", fontsize=8.8, color="white", fontweight="bold")
            else:
                ax.text(b.get_x() + b.get_width() / 2, v + 0.15, f"{v:.2f}", ha="center", va="bottom", fontsize=8.8, color="#0f172a", fontweight="bold")
    fig.suptitle(f"P12: Levenberg-Marquardt vs Gauss-Newton & GD (12 Seeds, Exact Jac Parity) — {verdict}", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(base / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P12] Verdict={verdict} ({verdict_zh}) | ill={ill_wins}/3 | well={wc_wins}/3 | cond_ill={out['regimes']['ill_conditioned']['median_cond_J_p0']} vs cond_wc={out['regimes']['well_conditioned']['median_cond_J_p0']}")
    for reg in ["ill_conditioned", "well_conditioned"]:
        print(" ", reg, {m: (out["regimes"][reg]["summary"][m]["mean_log10_res"], f"res={out['regimes'][reg]['summary'][m]['mean_res_evals']}", f"cens={out['regimes'][reg]['summary'][m]['floor_censored_seeds']}") for m in methods})

if __name__ == "__main__":
    main()
