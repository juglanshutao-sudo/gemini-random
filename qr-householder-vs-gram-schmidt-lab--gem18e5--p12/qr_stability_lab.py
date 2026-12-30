#!/usr/bin/env python3
"""Exploratory R&D Lab P12: QR Factorization Orthogonality — CGS vs MGS vs Householder vs Givens.
Preregistered Hypotheses (12 seeds, 40x25 matrices):
  H1 (well_conditioned, kappa=10): All 4 methods achieve orthogonality error ||Q^T Q - I||_F <= 1e-12.
  H2 (ill_conditioned, kappa=1e10): CGS orthogonality error > 1e-2 (catastrophic loss),
     while Householder & Givens stay <= 1e-12 (>= 1e8x smaller than CGS),
     and MGS improves over CGS by >= 1e3x.
"""
import argparse, json, math, time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

def qr_cgs(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    m, n = A.shape
    Q = np.zeros((m, n))
    R = np.zeros((n, n))
    for j in range(n):
        v = A[:, j].copy()
        if j > 0:
            R[:j, j] = Q[:, :j].T @ A[:, j]
            v = v - Q[:, :j] @ R[:j, j]
        R[j, j] = np.linalg.norm(v)
        Q[:, j] = v / R[j, j] if R[j, j] > 0 else 0.0
    return Q, R

def qr_mgs(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    m, n = A.shape
    Q = np.zeros((m, n))
    R = np.zeros((n, n))
    for j in range(n):
        v = A[:, j].copy()
        for i in range(j):
            R[i, j] = np.dot(Q[:, i], v)
            v = v - R[i, j] * Q[:, i]
        R[j, j] = np.linalg.norm(v)
        Q[:, j] = v / R[j, j] if R[j, j] > 0 else 0.0
    return Q, R

def qr_householder(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    m, n = A.shape
    R = A.copy()
    Q = np.eye(m)
    for k in range(n):
        x = R[k:, k]
        e1 = np.zeros_like(x); e1[0] = 1.0
        sign = 1.0 if x[0] >= 0 else -1.0
        u = x + sign * np.linalg.norm(x) * e1
        unorm = np.linalg.norm(u)
        if unorm == 0:
            continue
        v = u / unorm
        R[k:, k:] -= 2.0 * np.outer(v, v @ R[k:, k:])
        Q[:, k:] -= 2.0 * np.outer(Q[:, k:] @ v, v)
    return Q[:, :n], R[:n, :n]

def qr_givens(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    m, n = A.shape
    R = A.copy()
    Q = np.eye(m)
    for j in range(n):
        for i in range(m - 1, j, -1):
            a, b = R[i - 1, j], R[i, j]
            if b == 0.0:
                continue
            r = math.hypot(a, b)
            c, s = a / r, -b / r
            G = np.array([[c, -s], [s, c]])
            R[[i - 1, i], j:] = G @ R[[i - 1, i], j:]
            Q[:, [i - 1, i]] = Q[:, [i - 1, i]] @ G.T
    return Q[:, :n], R[:n, :n]

def make_matrix(rng: np.random.Generator, m: int, n: int, kappa: float) -> np.ndarray:
    U, _ = np.linalg.qr(rng.standard_normal((m, n)))
    V, _ = np.linalg.qr(rng.standard_normal((n, n)))
    s = np.geomspace(1.0, 1.0 / kappa, n)
    return (U * s) @ V.T

def run_experiment(seeds: int = 12) -> dict:
    methods = [("CGS", qr_cgs), ("MGS", qr_mgs), ("Householder", qr_householder), ("Givens", qr_givens)]
    scenarios = {"well_conditioned": 10.0, "ill_conditioned": 1e10}
    summary = {}
    for sc, kappa in scenarios.items():
        agg = {m: {"orth": [], "recon": [], "ms": []} for m, _ in methods}
        for sd in range(seeds):
            rng = np.random.default_rng(2000 + sd)
            A = make_matrix(rng, 40, 25, kappa)
            normA = np.linalg.norm(A, "fro")
            I = np.eye(25)
            for mname, fn in methods:
                t0 = time.perf_counter()
                Q, R = fn(A)
                dt = (time.perf_counter() - t0) * 1000.0
                orth = float(np.linalg.norm(Q.T @ Q - I, "fro"))
                recon = float(np.linalg.norm(Q @ R - A, "fro") / normA)
                agg[mname]["orth"].append(orth)
                agg[mname]["recon"].append(recon)
                agg[mname]["ms"].append(dt)
        summary[sc] = {
            m: {
                "mean_orth_err": float(np.mean(v["orth"])),
                "max_orth_err": float(np.max(v["orth"])),
                "mean_recon_err": float(np.mean(v["recon"])),
                "mean_ms": round(float(np.mean(v["ms"])), 3),
            }
            for m, v in agg.items()
        }
    wc = summary["well_conditioned"]
    ic = summary["ill_conditioned"]
    derived = {
        "h1_well_max_orth_err": max(wc[m]["mean_orth_err"] for m, _ in methods),
        "h2_ill_cgs_orth_err": ic["CGS"]["mean_orth_err"],
        "h2_ill_mgs_orth_err": ic["MGS"]["mean_orth_err"],
        "h2_ill_householder_orth_err": ic["Householder"]["mean_orth_err"],
        "h2_ill_givens_orth_err": ic["Givens"]["mean_orth_err"],
        "h2_ill_cgs_over_hh_ratio": round(ic["CGS"]["mean_orth_err"] / max(1e-30, ic["Householder"]["mean_orth_err"]), 1),
        "h2_ill_cgs_over_mgs_ratio": round(ic["CGS"]["mean_orth_err"] / max(1e-30, ic["MGS"]["mean_orth_err"]), 1),
    }
    return {"seeds": seeds, "summary": summary, "derived": derived}

def save_plot(res: dict, out_path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    keys = ["CGS", "MGS", "Householder", "Givens"]
    colors = ["#dc2626", "#f59e0b", "#16a34a", "#2563eb"]
    for ax, sc, title in [
        (axes[0], "well_conditioned", "Well-Conditioned (40×25, κ = 10)"),
        (axes[1], "ill_conditioned", "Ill-Conditioned (40×25, κ = 10¹⁰)"),
    ]:
        vals = [max(1e-16, res["summary"][sc][k]["mean_orth_err"]) for k in keys]
        bars = ax.bar(keys, vals, color=colors, width=0.55)
        ax.set_yscale("log")
        ax.set_ylim(1e-16, 60.0)
        ax.axhline(1e-12, color="#475569", linestyle="--", linewidth=1, label="1e-12 threshold")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Orthogonality Error ||QᵀQ − I||_F (log)")
        ax.grid(axis="y", alpha=0.25)
        ax.legend(fontsize=8, loc="upper right")
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width()/2, v * 1.6, f"{v:.1e}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    fig.suptitle("QR Factorization Orthogonality Loss: CGS vs MGS vs Householder vs Givens (12 Seeds)", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(out_path)
    plt.close(fig)

def self_test() -> int:
    A = make_matrix(np.random.default_rng(7), 20, 12, 10.0)
    for name, fn in [("CGS", qr_cgs), ("MGS", qr_mgs), ("HH", qr_householder), ("Givens", qr_givens)]:
        Q, R = fn(A)
        assert np.linalg.norm(Q @ R - A, "fro") / np.linalg.norm(A, "fro") < 1e-12, name
        assert np.linalg.norm(Q.T @ Q - np.eye(12), "fro") < 1e-12, name
    print("qr_stability_lab self-test: PASS (all 4 QR methods reconstruct & orthogonalize to < 1e-12)")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
