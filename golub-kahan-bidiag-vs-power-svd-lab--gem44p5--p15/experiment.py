import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201

class MatvecPairCounter:
    def __init__(self, A: np.ndarray):
        self.A = A
        self.mvs = 0

    def mv(self, X: np.ndarray) -> np.ndarray:
        cols = 1 if X.ndim == 1 else X.shape[1]
        self.mvs += cols
        return self.A @ X

    def rmv(self, Y: np.ndarray) -> np.ndarray:
        cols = 1 if Y.ndim == 1 else Y.shape[1]
        self.mvs += cols
        return self.A.T @ Y

def make_matrix(regime: str, seed: int, m: int = 120, n: int = 100):
    rng = np.random.default_rng(seed)
    U, _ = np.linalg.qr(rng.standard_normal((m, n)))
    V, _ = np.linalg.qr(rng.standard_normal((n, n)))
    if regime == "clustered_top":
        # Tightly clustered leading singular values: sigma_1=1.0, sigma_2=0.95..0.97, slow decay
        gap = rng.uniform(0.03, 0.05)
        s = np.array([1.0, 1.0 - gap, 1.0 - 2.0 * gap] + [0.85 * ((k + 1) ** (-0.45)) for k in range(3, n)])
    else:
        # Moderate geometric decay: sigma_k = r^k with r in [0.84, 0.90]
        r = rng.uniform(0.84, 0.90)
        s = r ** np.arange(n, dtype=np.float64)
    A = (U * s) @ V.T
    v0 = rng.standard_normal(n)
    v0 /= np.linalg.norm(v0)
    return A, float(s[0]), v0, rng

def svd_golub_kahan(mc: MatvecPairCounter, v0: np.ndarray, budget: int = 16) -> float:
    # k = budget // 2 bidiag steps -> exactly k mv + k rmv = 16 total matvecs!
    k = budget // 2
    m, n = mc.A.shape
    V = np.zeros((n, k + 1))
    U = np.zeros((m, k))
    B = np.zeros((k, k))
    V[:, 0] = v0 / np.linalg.norm(v0)
    for j in range(k):
        u = mc.mv(V[:, j])
        if j > 0:
            u -= B[j - 1, j] * U[:, j - 1]
        # Reorthogonalize against previous U columns
        for i in range(j):
            u -= float(np.dot(U[:, i], u)) * U[:, i]
        alpha = float(np.linalg.norm(u))
        B[j, j] = alpha
        if alpha < 1e-14:
            break
        U[:, j] = u / alpha
        v = mc.rmv(U[:, j]) - alpha * V[:, j]
        for i in range(j + 1):
            v -= float(np.dot(V[:, i], v)) * V[:, i]
        beta = float(np.linalg.norm(v))
        if j + 1 < k:
            B[j, j + 1] = beta
            if beta < 1e-14:
                break
            V[:, j + 1] = v / beta
    return float(np.linalg.svd(B, compute_uv=False)[0])

def svd_randomized(mc: MatvecPairCounter, v0: np.ndarray, rng: np.random.Generator, budget: int = 16) -> float:
    # Randomized SVD with q=1 power iteration and block size l=4:
    # Y = A Omega (4 mv), Z = A^T Y (4 rmv), Y2 = A Z (4 mv) -> Q, B = Q^T A (4 rmv) => total 16 matvecs!
    l = 4
    n = mc.A.shape[1]
    Omega = rng.standard_normal((n, l))
    Omega[:, 0] = v0
    Y = mc.mv(Omega)
    Q, _ = np.linalg.qr(Y)
    Z = mc.rmv(Q)
    Q2, _ = np.linalg.qr(Z)
    Y2 = mc.mv(Q2)
    Q3, _ = np.linalg.qr(Y2)
    B = mc.rmv(Q3).T
    return float(np.linalg.svd(B, compute_uv=False)[0])

def svd_subspace_iter(mc: MatvecPairCounter, v0: np.ndarray, rng: np.random.Generator, budget: int = 16) -> float:
    # Block size l=2, 4 full (A, A^T) iterations = 2 * 2 * 4 = 16 matvecs!
    l = 2
    n = mc.A.shape[1]
    V = np.column_stack([v0, rng.standard_normal(n)])
    V, _ = np.linalg.qr(V)
    for _ in range(budget // (2 * l)):
        U = mc.mv(V)
        U, _ = np.linalg.qr(U)
        W = mc.rmv(U)
        V, R = np.linalg.qr(W)
    return float(np.linalg.svd(R, compute_uv=False)[0])

def svd_power_iter(mc: MatvecPairCounter, v0: np.ndarray, budget: int = 16) -> float:
    # Single-vector power iteration: 8 pairs of (A v, A^T u) = 16 matvecs!
    v = v0.copy()
    sigma = 0.0
    for _ in range(budget // 2):
        u = mc.mv(v)
        sigma = float(np.linalg.norm(u))
        if sigma < 1e-14:
            break
        u /= sigma
        w = mc.rmv(u)
        nw = float(np.linalg.norm(w))
        if nw < 1e-14:
            break
        v = w / nw
    return sigma

def paired_t(a, b):
    d = np.asarray(a) - np.asarray(b)
    sd = float(np.std(d, ddof=1))
    t = float(np.mean(d) / (sd / np.sqrt(len(d)))) if sd > 1e-15 else 0.0
    return {"mean_diff": round(float(np.mean(d)), 5), "std_diff": round(sd, 5), "t_stat": round(t, 4)}

def run_self_test():
    A, s1, v0, rng = make_matrix("geometric_decay", 77)
    mc = MatvecPairCounter(A)
    est = svd_golub_kahan(mc, v0, budget=16)
    assert mc.mvs == 16 and abs(est - s1) / s1 < 1e-3, f"GK self-test failed: {abs(est-s1)}"

def main():
    run_self_test()
    seeds = list(range(4401, 4413))
    budget = 16
    methods = ["Golub_Kahan_Bidiag", "Randomized_SVD", "Subspace_Iter", "Power_Iter"]
    out = {"experiment": "golub_kahan_vs_rsvd_subspace_power_16matvecs", "seeds": seeds, "matvec_budget": budget, "overhead_note": "Comparisons enforce exact 16-matvec parity; Golub-Kahan uses full reorthogonalization (O(k^2(m+n)) extra inner-product work, negligible for large sparse A).", "t_crit_df11": T_CRIT_DF11, "regimes": {}}
    for reg in ["clustered_top", "geometric_decay"]:
        log_err = {m: [] for m in methods}
        censored = {m: 0 for m in methods}
        for s in seeds:
            A, s1, v0, rng = make_matrix(reg, s)
            runs = [
                ("Golub_Kahan_Bidiag", lambda mc: svd_golub_kahan(mc, v0, budget)),
                ("Randomized_SVD", lambda mc: svd_randomized(mc, v0, np.random.default_rng(s + 1000), budget)),
                ("Subspace_Iter", lambda mc: svd_subspace_iter(mc, v0, np.random.default_rng(s + 2000), budget)),
                ("Power_Iter", lambda mc: svd_power_iter(mc, v0, budget)),
            ]
            for m, fn in runs:
                mc = MatvecPairCounter(A)
                est = fn(mc)
                assert mc.mvs <= budget
                e = abs(est - s1) / s1
                if e <= 1e-14:
                    censored[m] += 1
                    e = 1e-14
                log_err[m].append(float(np.log10(e)))
        summary = {
            m: {
                "matvec_budget": budget,
                "mean_log10_rel_err": round(float(np.mean(log_err[m])), 4),
                "std_log10_rel_err": round(float(np.std(log_err[m], ddof=1)), 4),
                "floor_censored_seeds": censored[m],
            }
            for m in methods
        }
        tests = {b: paired_t(log_err["Golub_Kahan_Bidiag"], log_err[b]) for b in methods if b != "Golub_Kahan_Bidiag"}
        out["regimes"][reg] = {"summary": summary, "paired_t_gk_minus_baseline": tests, "per_seed_log10_rel_err": {m: [round(x, 5) for x in log_err[m]] for m in methods}}

    cl_t = out["regimes"]["clustered_top"]["paired_t_gk_minus_baseline"]
    ge_t = out["regimes"]["geometric_decay"]["paired_t_gk_minus_baseline"]
    cl_wins = sum(1 for b in cl_t if cl_t[b]["t_stat"] < -T_CRIT_DF11)
    ge_wins = sum(1 for b in ge_t if ge_t[b]["t_stat"] < -T_CRIT_DF11)
    if cl_wins == 3 and ge_wins == 3:
        verdict, verdict_zh = "SUPPORTED", "成立"
    elif cl_wins == 3 or ge_wins == 3:
        verdict, verdict_zh = "CONDITIONALLY SUPPORTED", "有条件成立"
    elif cl_wins >= 1 or ge_wins >= 1:
        verdict, verdict_zh = "PARTIALLY SUPPORTED", "部分成立"
    else:
        verdict, verdict_zh = "FALSIFIED", "已否证"
    out["verdict"] = verdict
    out["verdict_zh"] = verdict_zh
    out["verdict_reason"] = (
        f"Under exact 16-matvec parity (8 A + 8 A^T), Golub-Kahan bidiagonalization wins {cl_wins}/3 baselines on clustered-spectrum matrices "
        f"and {ge_wins}/3 on geometric-decay matrices."
    )
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    labels = ["Golub-Kahan\nBidiag (8)", "Randomized\nSVD (l=4,q=1)", "Subspace\nIter (l=2)", "Power\nIter (8)"]
    for ax, reg, title in zip(axes, ["clustered_top", "geometric_decay"], ["Clustered Leading Spectrum (16 mvs)", "Geometric Decay Spectrum (16 mvs)"]):
        means = [out["regimes"][reg]["summary"][m]["mean_log10_rel_err"] for m in methods]
        stds = [out["regimes"][reg]["summary"][m]["std_log10_rel_err"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("log10 Relative Error of σ₁ (lower is better)")
        ax.grid(axis="y", alpha=0.3)
        for b, v in zip(bars, means):
            ax.text(b.get_x() + b.get_width()/2, v * 0.5, f"{v:.2f}", ha="center", va="center", fontsize=8.8, color="white", fontweight="bold")
    fig.suptitle(f"P15: Golub-Kahan Bidiagonalization vs RSVD / Subspace / Power (12 Seeds) — {verdict}", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(base / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P15] Verdict={verdict} ({verdict_zh}) | clustered={cl_wins}/3 | geometric={ge_wins}/3")
    for reg in ["clustered_top", "geometric_decay"]:
        print(" ", reg, {m: (out["regimes"][reg]["summary"][m]["mean_log10_rel_err"], f"cens={out['regimes'][reg]['summary'][m]['floor_censored_seeds']}") for m in methods})

if __name__ == "__main__":
    main()
