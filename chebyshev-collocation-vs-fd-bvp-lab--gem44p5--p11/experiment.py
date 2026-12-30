import json
from pathlib import Path
import numpy as np
from scipy.interpolate import BarycentricInterpolator, CubicSpline
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201

def cheb_diff_matrix(M: int):
    # M+1 Chebyshev-Lobatto points on [-1, 1]
    j = np.arange(M + 1)
    x = np.cos(np.pi * j / M)
    c = np.ones(M + 1)
    c[0] = 2.0; c[-1] = 2.0
    c = c * ((-1.0) ** j)
    X = np.tile(x, (M + 1, 1))
    dX = X - X.T
    D = (np.outer(c, 1.0 / c)) / (dX + np.eye(M + 1))
    D = D - np.diag(np.sum(D, axis=1))
    return x, D

def make_bvp(regime: str, seed: int):
    rng = np.random.default_rng(seed)
    c0 = rng.uniform(1.0, 3.0)
    c1 = rng.uniform(0.3, 1.0)
    def coeff_c(x):
        return c0 + c1 * np.cos(np.pi * x)

    if regime == "smooth_analytic":
        # u(x) = (1 - x^2) * exp(a*x) * cos(b*x), higher b keeps Chebyshev error well above 1e-14 floor!
        a = rng.uniform(0.4, 0.9)
        b = rng.uniform(4.2, 6.2)
        def u_true(x):
            return (1.0 - x**2) * np.exp(a * x) * np.cos(b * x)
        def f_rhs(x):
            # Exact -u''(x) + c(x)*u(x) via analytic derivatives
            g = 1.0 - x**2; gp = -2.0 * x; gpp = -2.0
            e = np.exp(a * x)
            cs = np.cos(b * x); sn = np.sin(b * x)
            h = e * cs
            hp = e * (a * cs - b * sn)
            hpp = e * ((a**2 - b**2) * cs - 2.0 * a * b * sn)
            upp = gpp * h + 2.0 * gp * hp + g * hpp
            return -upp + coeff_c(x) * (g * h)
        return coeff_c, u_true, f_rhs
    else:
        # Weak-regularity C^(2,p-2) BVP: u(x) = (1 - x^2) * |x - x0|^p with p in [2.15,2.35] (u'' Holder continuous, u''' singular at x0)
        x0 = rng.uniform(-0.35, 0.35)
        p = rng.uniform(2.15, 2.35)
        def u_true(x):
            return (1.0 - x**2) * (np.abs(x - x0) ** p)
        def f_rhs(x):
            d = x - x0
            ad = np.maximum(np.abs(d), 1e-12)
            sgn = np.sign(d)
            g = 1.0 - x**2; gp = -2.0 * x; gpp = -2.0
            h = ad ** p
            hp = p * (ad ** (p - 1.0)) * sgn
            hpp = p * (p - 1.0) * (ad ** (p - 2.0))
            upp = gpp * h + 2.0 * gp * hp + g * hpp
            return -upp + coeff_c(x) * (g * h)
        return coeff_c, u_true, f_rhs

def solve_cheb(coeff_c, f_rhs, N_int: int, x_eval: np.ndarray):
    M = N_int + 1
    x, D = cheb_diff_matrix(M)
    D2 = D @ D
    xi = x[1:-1]
    A = -D2[1:-1, 1:-1] + np.diag(coeff_c(xi))
    ui = np.linalg.solve(A, f_rhs(xi))
    u_full = np.zeros(M + 1)
    u_full[1:-1] = ui
    return BarycentricInterpolator(x, u_full)(x_eval)

def solve_fd2(coeff_c, f_rhs, N_int: int, x_eval: np.ndarray):
    x = np.linspace(-1.0, 1.0, N_int + 2)
    h = x[1] - x[0]
    xi = x[1:-1]
    main = np.full(N_int, 2.0 / (h * h)) + coeff_c(xi)
    off = np.full(N_int - 1, -1.0 / (h * h))
    A = np.diag(main) + np.diag(off, 1) + np.diag(off, -1)
    u_full = np.zeros(N_int + 2)
    u_full[1:-1] = np.linalg.solve(A, f_rhs(xi))
    return CubicSpline(x, u_full)(x_eval)

def solve_fd4_numerov(coeff_c, f_rhs, N_int: int, x_eval: np.ndarray):
    # Numerov 4th-order scheme for -u'' + c(x)u = f(x) -> u'' = c(x)u - f(x)
    x = np.linspace(-1.0, 1.0, N_int + 2)
    h = x[1] - x[0]
    c_all = coeff_c(x)
    f_all = f_rhs(x)
    # -(u_{i-1} - 2u_i + u_{i+1})/h^2 + (1/12)(c_{i-1}u_{i-1} + 10c_i u_i + c_{i+1}u_{i+1}) = (1/12)(f_{i-1} + 10f_i + f_{i+1})
    A = np.zeros((N_int, N_int))
    rhs = np.zeros(N_int)
    for k in range(N_int):
        i = k + 1
        A[k, k] = 2.0 / (h * h) + (10.0 / 12.0) * c_all[i]
        if k > 0:
            A[k, k - 1] = -1.0 / (h * h) + (1.0 / 12.0) * c_all[i - 1]
        if k < N_int - 1:
            A[k, k + 1] = -1.0 / (h * h) + (1.0 / 12.0) * c_all[i + 1]
        rhs[k] = (f_all[i - 1] + 10.0 * f_all[i] + f_all[i + 1]) / 12.0
    u_full = np.zeros(N_int + 2)
    u_full[1:-1] = np.linalg.solve(A, rhs)
    return CubicSpline(x, u_full)(x_eval)

def solve_p1_fem(coeff_c, f_rhs, N_int: int, x_eval: np.ndarray):
    # Linear hat-function Galerkin FEM on N_int+1 uniform elements (2-pt Gauss quad per element)
    x = np.linspace(-1.0, 1.0, N_int + 2)
    h = x[1] - x[0]
    A = np.zeros((N_int, N_int))
    rhs = np.zeros(N_int)
    gp = np.array([-1.0 / np.sqrt(3.0), 1.0 / np.sqrt(3.0)])
    gw = np.array([1.0, 1.0])
    for e in range(N_int + 1):
        xl, xr = x[e], x[e + 1]
        xm = 0.5 * (xl + xr)
        Ke = np.array([[1.0, -1.0], [-1.0, 1.0]]) / h
        Me = np.zeros((2, 2))
        fe = np.zeros(2)
        for xi_q, w_q in zip(gp, gw):
            xq = xm + 0.5 * h * xi_q
            phi = np.array([0.5 * (1.0 - xi_q), 0.5 * (1.0 + xi_q)])
            Me += (0.5 * h * w_q) * coeff_c(xq) * np.outer(phi, phi)
            fe += (0.5 * h * w_q) * f_rhs(xq) * phi
        idx = [e - 1, e]
        for a_i in range(2):
            if 0 <= idx[a_i] < N_int:
                rhs[idx[a_i]] += fe[a_i]
                for b_i in range(2):
                    if 0 <= idx[b_i] < N_int:
                        A[idx[a_i], idx[b_i]] += Ke[a_i, b_i] + Me[a_i, b_i]
    u_full = np.zeros(N_int + 2)
    u_full[1:-1] = np.linalg.solve(A, rhs)
    return np.interp(x_eval, x, u_full)

def paired_t(a, b):
    d = np.asarray(a) - np.asarray(b)
    sd = float(np.std(d, ddof=1))
    t = float(np.mean(d) / (sd / np.sqrt(len(d)))) if sd > 1e-15 else 0.0
    return {"mean_diff": round(float(np.mean(d)), 5), "std_diff": round(sd, 5), "t_stat": round(t, 4)}

def run_self_test():
    c, u, f = make_bvp("smooth_analytic", 11)
    xs = np.linspace(-1.0, 1.0, 201)
    err = float(np.max(np.abs(solve_cheb(c, f, 17, xs) - u(xs))))
    assert err < 1e-5, f"Cheb BVP self-test failed: {err}"

def main():
    run_self_test()
    seeds = list(range(4401, 4413))
    x_eval = np.linspace(-1.0, 1.0, 401)
    solvers = {
        "Chebyshev_Collocation": solve_cheb,
        "Numerov_FD4": solve_fd4_numerov,
        "Central_FD2": solve_fd2,
        "Galerkin_P1_FEM": solve_p1_fem,
    }
    N_int = 15
    out = {"experiment": "chebyshev_collocation_vs_fd_fem_bvp_15dof", "seeds": seeds, "interior_dof": N_int, "parity_note": "Exact 15-interior-DOF grid parity (Chebyshev solves dense O(N^3) matrix vs tridiagonal O(N) for FD/FEM).", "t_crit_df11": T_CRIT_DF11, "regimes": {}}
    for reg in ["smooth_analytic", "weak_regularity_c1"]:
        log_err = {m: [] for m in solvers}
        censored = {m: 0 for m in solvers}
        for s in seeds:
            c, u, f = make_bvp(reg, s)
            yt = u(x_eval)
            for m, fn in solvers.items():
                yp = fn(c, f, N_int, x_eval)
                e = float(np.max(np.abs(yp - yt)))
                if not np.isfinite(e) or e > 1e6:
                    e = 1e6
                if e <= 1e-14:
                    censored[m] += 1
                    e = 1e-14
                log_err[m].append(float(np.log10(e)))
        summary = {
            m: {
                "interior_dof": N_int,
                "mean_log10_linf": round(float(np.mean(log_err[m])), 4),
                "std_log10_linf": round(float(np.std(log_err[m], ddof=1)), 4),
                "floor_censored_seeds": censored[m],
            }
            for m in solvers
        }
        tests = {b: paired_t(log_err["Chebyshev_Collocation"], log_err[b]) for b in solvers if b != "Chebyshev_Collocation"}
        out["regimes"][reg] = {"summary": summary, "paired_t_cheb_minus_baseline": tests, "per_seed_log10_linf": {m: [round(x, 5) for x in log_err[m]] for m in solvers}}

    sm_t = out["regimes"]["smooth_analytic"]["paired_t_cheb_minus_baseline"]
    wk_t = out["regimes"]["weak_regularity_c1"]["paired_t_cheb_minus_baseline"]
    sm_wins = sum(1 for b in sm_t if sm_t[b]["t_stat"] < -T_CRIT_DF11)
    wk_wins = sum(1 for b in wk_t if wk_t[b]["t_stat"] < -T_CRIT_DF11)
    if sm_wins == 3 and wk_wins == 3:
        verdict, verdict_zh = "SUPPORTED", "成立"
    elif sm_wins == 3:
        verdict, verdict_zh = "CONDITIONALLY SUPPORTED", "有条件成立"
    elif sm_wins >= 1 or wk_wins >= 1:
        verdict, verdict_zh = "PARTIALLY SUPPORTED", "部分成立"
    else:
        verdict, verdict_zh = "FALSIFIED", "已否证"
    out["verdict"] = verdict
    out["verdict_zh"] = verdict_zh
    out["verdict_reason"] = (
        f"At exact 15-interior-DOF parity on [-1,1], Chebyshev spectral collocation wins {sm_wins}/3 baselines on smooth analytic BVPs "
        f"(vs Numerov FD4 t={sm_t['Numerov_FD4']['t_stat']}) and {wk_wins}/3 on weak-regularity C^(2,p-2) BVPs."
    )
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    methods = list(solvers.keys())
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    labels = ["Chebyshev\nCollocation", "Numerov\nFD4", "Central\nFD2", "Galerkin\nP1 FEM"]
    for ax, reg, title in zip(axes, ["smooth_analytic", "weak_regularity_c1"], ["Smooth Analytic BVP (15 DOF)", "Weak-Regularity C²˒ᵖ⁻² BVP (15 DOF)"]):
        means = [out["regimes"][reg]["summary"][m]["mean_log10_linf"] for m in methods]
        stds = [out["regimes"][reg]["summary"][m]["std_log10_linf"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("log10 L_inf Error (lower is better)")
        ax.grid(axis="y", alpha=0.3)
        for b, v in zip(bars, means):
            ax.text(b.get_x() + b.get_width()/2, v * 0.5, f"{v:.2f}", ha="center", va="center", fontsize=8.8, color="white", fontweight="bold")
    fig.suptitle(f"P11: Chebyshev Collocation vs FD4 / FD2 / P1-FEM BVP (12 Seeds, 15 DOF) — {verdict}", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(base / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P11] Verdict={verdict} ({verdict_zh}) | smooth={sm_wins}/3 | weak={wk_wins}/3")
    for reg in ["smooth_analytic", "weak_regularity_c1"]:
        print(" ", reg, {m: (out["regimes"][reg]["summary"][m]["mean_log10_linf"], f"cens={out['regimes'][reg]['summary'][m]['floor_censored_seeds']}") for m in methods})

if __name__ == "__main__":
    main()
