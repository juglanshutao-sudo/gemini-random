#!/usr/bin/env python3
"""
Batch 41 - P12 (Exploratory R&D):
3D Point-Cloud Registration under Noise & Anisotropic Shear:
Kabsch SVD Orthogonal Procrustes vs Horn Unit-Quaternion vs Unconstrained Affine LS vs Centroid Translation.
"""
import argparse
import json
import math
import os
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4101, 4113))  # 12 seeds, df=11, t_crit=2.201
T_CRIT_DF11 = 2.201


def paired_ttest(a, b, tol=1e-12):
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    n = len(diff)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    if abs(mean_d) < tol and sd_d < tol:
        return mean_d, sd_d, 0.0, False
    t_val = (0.0 if mean_d == 0.0 else math.copysign(999.0, mean_d)) if sd_d == 0.0 else mean_d / (sd_d / math.sqrt(n))
    return mean_d, sd_d, float(t_val), abs(t_val) > T_CRIT_DF11


def random_rotation(rng):
    # Uniform SO(3) via QR with positive diagonal
    M = rng.normal(size=(3, 3))
    Q, R = np.linalg.qr(M)
    Q = Q @ np.diag(np.where(np.diag(R) >= 0.0, 1.0, -1.0))
    if np.linalg.det(Q) < 0:
        Q[:, 0] *= -1.0
    return Q


def generate_clouds(seed, n_train=60, n_test=200, noise_std=0.25, anisotropic=False):
    rng = np.random.default_rng(seed)
    P_tr = rng.normal(0.0, 1.5, size=(n_train, 3))
    P_te = rng.normal(0.0, 1.5, size=(n_test, 3))
    R_true = random_rotation(rng)
    t_true = rng.uniform(-3.0, 3.0, size=(1, 3))
    if anisotropic:
        S = np.array([[1.25, 0.18, 0.0], [0.0, 0.82, 0.12], [0.0, 0.0, 1.15]])
        A_true = R_true @ S
    else:
        A_true = R_true
    Q_tr = P_tr @ A_true.T + t_true + rng.normal(0.0, noise_std, size=(n_train, 3))
    Q_te_clean = P_te @ A_true.T + t_true
    return P_tr, Q_tr, P_te, Q_te_clean


def fit_kabsch_svd(P, Q):
    mu_p = np.mean(P, axis=0, keepdims=True)
    mu_q = np.mean(Q, axis=0, keepdims=True)
    Pc = P - mu_p
    Qc = Q - mu_q
    H = Pc.T @ Qc
    U, _, Vt = np.linalg.svd(H)
    d = 1.0 if np.linalg.det(Vt.T @ U.T) >= 0.0 else -1.0
    R = Vt.T @ np.diag([1.0, 1.0, d]) @ U.T
    t = mu_q - mu_p @ R.T
    return R, t


def fit_horn_quaternion(P, Q):
    mu_p = np.mean(P, axis=0, keepdims=True)
    mu_q = np.mean(Q, axis=0, keepdims=True)
    Pc = P - mu_p
    Qc = Q - mu_q
    M = Pc.T @ Qc
    Sxx, Sxy, Sxz = M[0, 0], M[0, 1], M[0, 2]
    Syx, Syy, Syz = M[1, 0], M[1, 1], M[1, 2]
    Szx, Szy, Szz = M[2, 0], M[2, 1], M[2, 2]
    N = np.array([
        [Sxx + Syy + Szz, Syz - Szy, Szx - Sxz, Sxy - Syx],
        [Syz - Szy, Sxx - Syy - Szz, Sxy + Syx, Szx + Sxz],
        [Szx - Sxz, Sxy + Syx, -Sxx + Syy - Szz, Syz + Szy],
        [Sxy - Syx, Szx + Sxz, Syz + Szy, -Sxx - Syy + Szz],
    ], dtype=float)
    evals, evecs = np.linalg.eigh(N)
    q = evecs[:, int(np.argmax(evals))]
    w, x, y, z = q[0], q[1], q[2], q[3]
    R = np.array([
        [1 - 2*(y*y + z*z), 2*(x*y - w*z), 2*(x*z + w*y)],
        [2*(x*y + w*z), 1 - 2*(x*x + z*z), 2*(y*z - w*x)],
        [2*(x*z - w*y), 2*(y*z + w*x), 1 - 2*(x*x + y*y)],
    ], dtype=float)
    t = mu_q - mu_p @ R.T
    return R, t


def fit_affine_ls(P, Q):
    mu_p = np.mean(P, axis=0, keepdims=True)
    mu_q = np.mean(Q, axis=0, keepdims=True)
    Pc = P - mu_p
    Qc = Q - mu_q
    At, _, _, _ = np.linalg.lstsq(Pc, Qc, rcond=None)
    A = At.T
    t = mu_q - mu_p @ A.T
    return A, t


def fit_centroid_only(P, Q):
    mu_p = np.mean(P, axis=0, keepdims=True)
    mu_q = np.mean(Q, axis=0, keepdims=True)
    return np.eye(3), mu_q - mu_p


def evaluate_regime(anisotropic, noise_std=0.35):
    methods = ["Kabsch_SVD", "Horn_Quat", "Affine_LS", "Centroid_Only"]
    rmses = {m: [] for m in methods}
    times_ms = {m: [] for m in methods}

    for seed in SEEDS:
        P_tr, Q_tr, P_te, Q_te_clean = generate_clouds(seed, n_train=40, n_test=200, noise_std=noise_std, anisotropic=anisotropic)
        for name, fn in [
            ("Kabsch_SVD", lambda: fit_kabsch_svd(P_tr, Q_tr)),
            ("Horn_Quat", lambda: fit_horn_quaternion(P_tr, Q_tr)),
            ("Affine_LS", lambda: fit_affine_ls(P_tr, Q_tr)),
            ("Centroid_Only", lambda: fit_centroid_only(P_tr, Q_tr)),
        ]:
            t0 = time.perf_counter()
            A_hat, t_hat = fn()
            dt = (time.perf_counter() - t0) * 1000.0
            Q_pred = P_te @ A_hat.T + t_hat
            rmse = float(np.sqrt(np.mean(np.sum((Q_pred - Q_te_clean) ** 2, axis=1))))
            rmses[name].append(rmse)
            times_ms[name].append(dt)

    summary = {}
    for m in methods:
        summary[m] = {
            "rmse_mean": float(np.mean(rmses[m])),
            "rmse_std": float(np.std(rmses[m], ddof=1)),
            "runtime_ms_mean": float(np.mean(times_ms[m])),
            "per_seed_rmse": [float(v) for v in rmses[m]],
        }
    tests = {}
    for base in ["Horn_Quat", "Affine_LS", "Centroid_Only"]:
        md, sd, tv, sig = paired_ttest(rmses["Kabsch_SVD"], rmses[base], tol=1e-12)
        tests[f"Kabsch_SVD_vs_{base}"] = {
            "mean_diff": md,
            "sd_diff": sd,
            "t_stat": tv,
            "significant_better": bool(sig and md < 0),
        }
    return summary, tests


def self_test():
    P_tr, Q_tr, P_te, Q_te = generate_clouds(4101, noise_std=0.0, anisotropic=False)
    Rk, tk = fit_kabsch_svd(P_tr, Q_tr)
    Rh, th = fit_horn_quaternion(P_tr, Q_tr)
    assert abs(np.linalg.det(Rk) - 1.0) < 1e-12
    assert float(np.max(np.abs(Rk - Rh))) < 1e-10
    err = float(np.max(np.abs(P_te @ Rk.T + tk - Q_te)))
    assert err < 1e-10, f"Exact rigid recovery failed: {err}"
    print("SELF-TEST PASS: Kabsch SVD & Horn Quaternion match to <1e-10 on exact SO(3) rigid motion.")


def run_benchmark(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sum_rig, tests_rig = evaluate_regime(anisotropic=False, noise_std=0.35)
    sum_ani, tests_ani = evaluate_regime(anisotropic=True, noise_std=0.35)

    # Hypothesis: Kabsch SVD beats Affine_LS & Centroid_Only on noisy rigid motion (and matches Horn_Quat)
    beats_rigid = tests_rig["Kabsch_SVD_vs_Affine_LS"]["significant_better"] and tests_rig["Kabsch_SVD_vs_Centroid_Only"]["significant_better"]
    beats_ani = tests_ani["Kabsch_SVD_vs_Affine_LS"]["significant_better"]

    if beats_rigid and beats_ani:
        verdict_cn, verdict_en = "成立", "SUPPORTED"
    elif beats_rigid and not beats_ani:
        verdict_cn, verdict_en = "有条件成立", "CONDITIONALLY SUPPORTED"
    elif tests_rig["Kabsch_SVD_vs_Centroid_Only"]["significant_better"]:
        verdict_cn, verdict_en = "部分成立", "PARTIALLY SUPPORTED"
    else:
        verdict_cn, verdict_en = "已否证", "FALSIFIED"

    results = {
        "project": "procrustes-orthogonal-affine-kabsch-lab--gem41k8--p12",
        "seeds": SEEDS,
        "t_crit_df11": T_CRIT_DF11,
        "verdict_cn": verdict_cn,
        "verdict_en": verdict_en,
        "regime_noisy_rigid": {"summary": sum_rig, "paired_tests": tests_rig},
        "regime_anisotropic_shear": {"summary": sum_ani, "paired_tests": tests_ani},
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    methods = ["Kabsch_SVD", "Horn_Quat", "Affine_LS", "Centroid_Only"]
    labels = ["Kabsch SVD\n(Orthogonal)", "Horn\nQuaternion", "Unconstrained\nAffine LS", "Centroid\nOnly"]
    colors = ["#059669", "#0891b2", "#d97706", "#dc2626"]

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.9), dpi=140)
    for ax, (title, summ) in zip(
        axes,
        [("Noisy Rigid Motion SO(3) (Primary)", sum_rig), ("Anisotropic Shear Motion (Control)", sum_ani)],
    ):
        means = [max(summ[m]["rmse_mean"], 1e-6) for m in methods]
        x_pos = np.arange(len(methods))
        bars = ax.bar(x_pos, means, color=colors, alpha=0.9, edgecolor="#1e293b", linewidth=0.8)
        ax.set_yscale("log")
        ax.set_ylim(min(means) * 0.4, max(means) * 4.5)
        for bar, m_val, meth in zip(bars, means, methods):
            sd = summ[meth]["rmse_std"]
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                m_val * 1.22,
                f"{m_val:.4f}\n(±{sd:.3f})",
                ha="center",
                va="bottom",
                fontsize=8.3,
                color="#0f172a",
            )
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, fontsize=9)
        ax.set_ylabel("Out-of-Sample 3D Alignment RMSE (log scale)", fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", which="both", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    fig.suptitle(
        f"P12 3D Point-Cloud Registration: Kabsch & Horn vs Affine LS (12 Seeds) | Verdict: {verdict_en}",
        fontsize=12,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)

    print(f"P12 Verdict: {verdict_cn} ({verdict_en})")
    for reg_name, summ, tst in [("Noisy Rigid", sum_rig, tests_rig), ("Anisotropic", sum_ani, tests_ani)]:
        print(f"  [{reg_name}]")
        for m in methods:
            print(f"    {m:14s}: RMSE={summ[m]['rmse_mean']:.5f} +/- {summ[m]['rmse_std']:.5f}, {summ[m]['runtime_ms_mean']:.3f}ms")
        for k, v in tst.items():
            print(f"    t-test {k}: diff={v['mean_diff']:+.5f}, t={v['t_stat']:+.2f}, sig={v['significant_better']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--out-dir", default=os.path.dirname(os.path.abspath(__file__)))
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        self_test()
        run_benchmark(args.out_dir)
