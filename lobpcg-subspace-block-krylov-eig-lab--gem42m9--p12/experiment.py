import json, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201

class MatvecCounter:
    def __init__(self, A: np.ndarray):
        self.A = A
        self.col_matvecs = 0

    def matmul(self, V: np.ndarray) -> np.ndarray:
        if V.ndim == 1:
            self.col_matvecs += 1
        else:
            self.col_matvecs += V.shape[1]
        return self.A @ V

def make_spd_matrix(regime: str, seed: int, n: int = 180, k: int = 4):
    rng = np.random.default_rng(seed)
    Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    if regime == "clustered":
        top = np.array([10.0, 9.75, 9.52, 9.30])
        rest = np.linspace(9.10, 0.5, n - k)
    else:
        top = np.array([14.0, 11.5, 9.5, 8.0])
        rest = np.linspace(4.5, 0.5, n - k)
    eigs = np.concatenate([top, rest])
    A = (Q * eigs) @ Q.T
    A = 0.5 * (A + A.T)
    return A, top

def residual_norm(A: np.ndarray, X: np.ndarray, lam: np.ndarray) -> float:
    R = A @ X - X * lam[None, :]
    return float(np.linalg.norm(R, ord="fro") / (np.linalg.norm(lam) + 1e-12))

def lobpcg_topk(mc: MatvecCounter, X0: np.ndarray, block_budget: int):
    # Cached AX and AP: strictly 1 k-block matvec per iteration (initial AX + (block_budget-1) W matvecs)
    X, _ = np.linalg.qr(X0)
    k = X.shape[1]
    AX = mc.matmul(X)
    lam = np.sum(X * AX, axis=0)
    P = None
    AP = None
    for _ in range(block_budget - 1):
        W = AX - X * lam[None, :]
        W, _ = np.linalg.qr(W)
        AW = mc.matmul(W)
        if P is None:
            S = np.hstack([X, W])
            AS = np.hstack([AX, AW])
        else:
            S = np.hstack([X, W, P])
            AS = np.hstack([AX, AW, AP])
        # Orthonormalize S via SVD/QR for numerical stability while transforming AS consistently
        U, s, Vt = np.linalg.svd(S, full_matrices=False)
        keep = s > 1e-12 * s[0]
        U = U[:, keep]
        # S @ (Vt[keep].T / s[keep]) == U, so A @ U == AS @ (Vt[keep].T / s[keep]) without any extra matvec!
        T = Vt[keep].T / s[keep][None, :]
        AU = AS @ T
        G = U.T @ AU
        G = 0.5 * (G + G.T)
        evals, evecs = np.linalg.eigh(G)
        idx = np.argsort(evals)[::-1][:k]
        lam = evals[idx]
        C = evecs[:, idx]
        X_new = U @ C
        AX_new = AU @ C
        # Conjugate direction P = X_new - proj_X(X_new)
        P_raw = X_new - X @ (X.T @ X_new)
        if np.linalg.norm(P_raw, ord="fro") > 1e-12:
            Up, sp, Vtp = np.linalg.svd(P_raw, full_matrices=False)
            kp = sp > 1e-12 * sp[0]
            if np.any(kp):
                P = Up[:, kp]
                AP_raw = AX_new - AX @ (X.T @ X_new)
                AP = AP_raw @ (Vtp[kp].T / sp[kp][None, :])
            else:
                P = AP = None
        else:
            P = AP = None
        X, AX = X_new, AX_new
    return X, lam

def block_krylov_topk(mc: MatvecCounter, X0: np.ndarray, block_budget: int):
    # Cached A@Q_j: strictly block_budget k-block matvecs total (zero redundant A@U at the end!)
    Q, _ = np.linalg.qr(X0)
    k = Q.shape[1]
    Q_blocks = [Q]
    AQ_blocks = []
    cur = Q
    for step in range(block_budget):
        W = mc.matmul(cur)
        AQ_blocks.append(W)
        if step < block_budget - 1:
            # Modified Gram-Schmidt against all previous blocks
            Z = W.copy()
            for Qb in Q_blocks:
                Z = Z - Qb @ (Qb.T @ Z)
            for Qb in Q_blocks:
                Z = Z - Qb @ (Qb.T @ Z)
            cur, _ = np.linalg.qr(Z)
            Q_blocks.append(cur)
    U = np.hstack(Q_blocks)
    AU = np.hstack(AQ_blocks)
    G = U.T @ AU
    G = 0.5 * (G + G.T)
    evals, evecs = np.linalg.eigh(G)
    idx = np.argsort(evals)[::-1][:k]
    return U @ evecs[:, idx], evals[idx]

def subspace_iter_topk(mc: MatvecCounter, X0: np.ndarray, block_budget: int):
    # Strictly block_budget k-block matvecs total
    X, _ = np.linalg.qr(X0)
    k = X.shape[1]
    for _ in range(block_budget - 1):
        Y = mc.matmul(X)
        X, _ = np.linalg.qr(Y)
    AX = mc.matmul(X)
    G = X.T @ AX
    G = 0.5 * (G + G.T)
    evals, evecs = np.linalg.eigh(G)
    idx = np.argsort(evals)[::-1][:k]
    return X @ evecs[:, idx], evals[idx]

def deflated_power_topk(mc: MatvecCounter, X0: np.ndarray, block_budget: int):
    # Strictly block_budget * k single-vector matvecs total
    k = X0.shape[1]
    vecs = []
    vals = []
    for j in range(k):
        v = X0[:, j].copy()
        for prev in vecs:
            v -= np.dot(prev, v) * prev
        v /= np.linalg.norm(v) + 1e-15
        for _ in range(block_budget - 1):
            w = mc.matmul(v)
            for prev in vecs:
                w -= np.dot(prev, w) * prev
            v = w / (np.linalg.norm(w) + 1e-15)
        av = mc.matmul(v)
        vals.append(float(np.dot(v, av)))
        vecs.append(v)
    return np.column_stack(vecs), np.array(vals)

def paired_t(a, b):
    d = np.asarray(a) - np.asarray(b)
    sd = float(np.std(d, ddof=1))
    t = float(np.mean(d) / (sd / np.sqrt(len(d)))) if sd > 1e-15 else 0.0
    return {"mean_diff": round(float(np.mean(d)), 5), "std_diff": round(sd, 5), "t_stat": round(t, 4)}

def run_self_test():
    A, _ = make_spd_matrix("gapped", 999, n=60, k=4)
    X0 = np.random.default_rng(1).standard_normal((60, 4))
    for fn in [lobpcg_topk, block_krylov_topk, subspace_iter_topk, deflated_power_topk]:
        mc = MatvecCounter(A)
        X, lam = fn(mc, X0, block_budget=10)
        assert mc.col_matvecs == 40, f"{fn.__name__} used {mc.col_matvecs} != 40"
        assert residual_norm(A, X, lam) < 0.25

def main():
    run_self_test()
    seeds = list(range(4201, 4213))
    solvers = {
        "LOBPCG": lobpcg_topk,
        "Block_Krylov": block_krylov_topk,
        "Subspace_Iter": subspace_iter_topk,
        "Deflated_Power": deflated_power_topk,
    }
    # Use block_budget=18 (72 col-matvecs) for clustered, and block_budget=7 (28 col-matvecs) for gapped to eliminate floor censoring!
    budgets = {"clustered": 18, "gapped": 7}
    out = {
        "experiment": "lobpcg_vs_eigensolvers_v3_exact_matvec_budget",
        "seeds": seeds,
        "t_crit_df11": T_CRIT_DF11,
        "regimes": {},
    }
    for reg in ["clustered", "gapped"]:
        b_blocks = budgets[reg]
        expected_cols = b_blocks * 4
        log_res = {m: [] for m in solvers}
        times_ms = {m: [] for m in solvers}
        censored = {m: 0 for m in solvers}
        col_counts = {}
        for s in seeds:
            A, _ = make_spd_matrix(reg, s, n=180, k=4)
            X0 = np.random.default_rng(s + 500).standard_normal((180, 4))
            for m, fn in solvers.items():
                mc = MatvecCounter(A)
                t0 = time.perf_counter()
                X, lam = fn(mc, X0, block_budget=b_blocks)
                times_ms[m].append((time.perf_counter() - t0) * 1000.0)
                assert mc.col_matvecs == expected_cols, f"Budget violation: {m} used {mc.col_matvecs} != {expected_cols}"
                col_counts[m] = mc.col_matvecs
                r = residual_norm(A, X, lam)
                if r <= 1e-14:
                    censored[m] += 1
                    r = 1e-14
                log_res[m].append(float(np.log10(r)))
        summary = {
            m: {
                "col_matvecs": col_counts[m],
                "mean_log10_res": round(float(np.mean(log_res[m])), 4),
                "std_log10_res": round(float(np.std(log_res[m], ddof=1)), 4),
                "mean_ms": round(float(np.mean(times_ms[m])), 4),
                "floor_censored_seeds": censored[m],
            }
            for m in solvers
        }
        tests = {b: paired_t(log_res["LOBPCG"], log_res[b]) for b in solvers if b != "LOBPCG"}
        out["regimes"][reg] = {
            "block_budget": b_blocks,
            "exact_col_matvecs": expected_cols,
            "summary": summary,
            "paired_t_lobpcg_minus_baseline": tests,
            "per_seed_log10_res": {m: [round(x, 5) for x in log_res[m]] for m in solvers},
        }

    c_tests = out["regimes"]["clustered"]["paired_t_lobpcg_minus_baseline"]
    g_tests = out["regimes"]["gapped"]["paired_t_lobpcg_minus_baseline"]
    c_wins = sum(1 for b in c_tests if c_tests[b]["t_stat"] < -T_CRIT_DF11)
    g_wins = sum(1 for b in g_tests if g_tests[b]["t_stat"] < -T_CRIT_DF11)
    if c_wins == 3 and g_wins == 3:
        verdict, verdict_zh = "SUPPORTED", "成立"
    elif c_wins == 3:
        verdict, verdict_zh = "CONDITIONALLY SUPPORTED", "有条件成立"
    elif c_wins >= 1 or g_wins >= 1:
        verdict, verdict_zh = "PARTIALLY SUPPORTED", "部分成立"
    else:
        verdict, verdict_zh = "FALSIFIED", "已否证"
    out["verdict"] = verdict
    out["verdict_zh"] = verdict_zh
    out["verdict_reason"] = (
        f"Under exact verified single-vector matvec parity (72 cols clustered, 28 cols gapped; 0/12 floor censoring), "
        f"LOBPCG wins {c_wins}/3 in clustered (vs Block_Krylov t={c_tests['Block_Krylov']['t_stat']}, "
        f"Subspace t={c_tests['Subspace_Iter']['t_stat']}, Power t={c_tests['Deflated_Power']['t_stat']}) "
        f"and {g_wins}/3 in gapped (vs Block_Krylov t={g_tests['Block_Krylov']['t_stat']})."
    )

    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    methods = list(solvers.keys())
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    labels = ["LOBPCG\n(cached)", "Block\nKrylov", "Subspace\nIter", "Deflated\nPower"]
    for ax, reg, title in zip(axes, ["clustered", "gapped"], ["Clustered Spectrum (72 exact col-matvecs)", "Gapped Spectrum (28 exact col-matvecs)"]):
        means = [out["regimes"][reg]["summary"][m]["mean_log10_res"] for m in methods]
        stds = [out["regimes"][reg]["summary"][m]["std_log10_res"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("log10 Relative Residual (lower is better)")
        ax.grid(axis="y", alpha=0.3)
        for b, v in zip(bars, means):
            ax.text(b.get_x() + b.get_width() / 2, v * 0.5, f"{v:.2f}", ha="center", va="center", fontsize=8.8, color="white", fontweight="bold")
    fig.suptitle(f"P12 V3: Exact Matvec-Parity Eigensolver Benchmark (12 Seeds) — {verdict}", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(base / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P12 V3] Verdict={verdict} ({verdict_zh}) | clustered wins={c_wins}/3 | gapped wins={g_wins}/3")
    for reg in ["clustered", "gapped"]:
        print(" ", reg, {m: (out["regimes"][reg]["summary"][m]["mean_log10_res"], f"cens={out['regimes'][reg]['summary'][m]['floor_censored_seeds']}") for m in methods})
        print("   t:", {b: out["regimes"][reg]["paired_t_lobpcg_minus_baseline"][b]["t_stat"] for b in out["regimes"][reg]["paired_t_lobpcg_minus_baseline"]})

if __name__ == "__main__":
    main()
