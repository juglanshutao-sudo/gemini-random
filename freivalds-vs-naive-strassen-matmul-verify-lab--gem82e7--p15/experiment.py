#!/usr/bin/env python3
"""Batch 82 P15: Freivalds Randomized MatMul Verification vs Naive, Strassen-Block, and Row-Sample Lab."""
import json
import math
import random
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201
SEEDS = [401 + i for i in range(12)]


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    sd_d = math.sqrt(var_d)
    if sd_d == 0.0:
        return {"mean_diff": mean_d, "sd_diff": 0.0, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {
        "mean_diff": mean_d, "sd_diff": sd_d, "t_stat": t_stat,
        "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False,
    }


def matmul_naive(A, B):
    n = len(A)
    BT = list(zip(*B))
    return [[sum(a * b for a, b in zip(row, col)) for col in BT] for row in A]


def mat_add(A, B):
    return [[a + b for a, b in zip(ra, rb)] for ra, rb in zip(A, B)]


def mat_sub(A, B):
    return [[a - b for a, b in zip(ra, rb)] for ra, rb in zip(A, B)]


def matmul_strassen(A, B, leaf: int = 16):
    n = len(A)
    if n <= leaf or (n % 2) != 0:
        return matmul_naive(A, B)
    m = n // 2
    A11 = [r[:m] for r in A[:m]]
    A12 = [r[m:] for r in A[:m]]
    A21 = [r[:m] for r in A[m:]]
    A22 = [r[m:] for r in A[m:]]
    B11 = [r[:m] for r in B[:m]]
    B12 = [r[m:] for r in B[:m]]
    B21 = [r[:m] for r in B[m:]]
    B22 = [r[m:] for r in B[m:]]

    M1 = matmul_strassen(mat_add(A11, A22), mat_add(B11, B22), leaf)
    M2 = matmul_strassen(mat_add(A21, A22), B11, leaf)
    M3 = matmul_strassen(A11, mat_sub(B12, B22), leaf)
    M4 = matmul_strassen(A22, mat_sub(B21, B11), leaf)
    M5 = matmul_strassen(mat_add(A11, A12), B22, leaf)
    M6 = matmul_strassen(mat_sub(A21, A11), mat_add(B11, B12), leaf)
    M7 = matmul_strassen(mat_sub(A12, A22), mat_add(B21, B22), leaf)

    C11 = mat_add(mat_sub(mat_add(M1, M4), M5), M7)
    C12 = mat_add(M3, M5)
    C21 = mat_add(M2, M4)
    C22 = mat_add(mat_sub(mat_add(M1, M3), M2), M6)
    return [C11[i] + C12[i] for i in range(m)] + [C21[i] + C22[i] for i in range(m)]


def verify_naive(A, B, C) -> bool:
    return matmul_naive(A, B) == C


def verify_strassen(A, B, C) -> bool:
    return matmul_strassen(A, B, leaf=16) == C


def verify_freivalds(A, B, C, rounds: int, rng: random.Random) -> bool:
    n = len(A)
    for _ in range(rounds):
        r = [rng.getrandbits(1) for _ in range(n)]
        br = [sum(b * rv for b, rv in zip(row, r)) for row in B]
        abr = [sum(a * bv for a, bv in zip(row, br)) for row in A]
        cr = [sum(c * rv for c, rv in zip(row, r)) for row in C]
        if abr != cr:
            return False
    return True


def verify_row_sample(A, B, C, n_rows: int, rng: random.Random) -> bool:
    n = len(A)
    BT = list(zip(*B))
    rows = rng.sample(range(n), n_rows)
    for i in rows:
        expected_row = [sum(a * b for a, b in zip(A[i], col)) for col in BT]
        if expected_row != C[i]:
            return False
    return True


def run_experiment():
    n = 64  # power of 2 for exact Strassen
    k_rounds = 10
    sample_rows = 4
    n_faults_per_seed = 10

    methods = ["Freivalds_k10", "Naive_O3", "Strassen_L16", "RowSample_r4"]
    ms_rec = {m: [] for m in methods}
    detect_rec = {m: [] for m in methods}

    for sd in SEEDS:
        rng = random.Random(sd)
        A = [[rng.randint(-5, 5) for _ in range(n)] for _ in range(n)]
        B = [[rng.randint(-5, 5) for _ in range(n)] for _ in range(n)]
        C_true = matmul_naive(A, B)

        # Correct product check + timing
        t0 = time.perf_counter()
        assert verify_freivalds(A, B, C_true, k_rounds, random.Random(sd + 1000))
        ms_rec["Freivalds_k10"].append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        assert verify_naive(A, B, C_true)
        ms_rec["Naive_O3"].append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        assert verify_strassen(A, B, C_true)
        ms_rec["Strassen_L16"].append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        assert verify_row_sample(A, B, C_true, sample_rows, random.Random(sd + 2000))
        ms_rec["RowSample_r4"].append((time.perf_counter() - t0) * 1000.0)

        # Adversarial single-entry fault injection detection rate
        hits = {m: 0 for m in methods}
        for f_idx in range(n_faults_per_seed):
            C_bad = [row[:] for row in C_true]
            ri, ci = rng.randrange(n), rng.randrange(n)
            C_bad[ri][ci] += 1  # minimal +/-1 adversarial corruption
            if not verify_freivalds(A, B, C_bad, k_rounds, random.Random(sd * 100 + f_idx)):
                hits["Freivalds_k10"] += 1
            if not verify_naive(A, B, C_bad):
                hits["Naive_O3"] += 1
            if not verify_strassen(A, B, C_bad):
                hits["Strassen_L16"] += 1
            if not verify_row_sample(A, B, C_bad, sample_rows, random.Random(sd * 200 + f_idx)):
                hits["RowSample_r4"] += 1
        for m in methods:
            detect_rec[m].append(hits[m] / n_faults_per_seed)

    summary = {}
    for m in methods:
        summary[m] = {
            "mean_ms": sum(ms_rec[m]) / len(SEEDS),
            "mean_detect_rate": sum(detect_rec[m]) / len(SEEDS),
        }

    tests = {
        "Freivalds_vs_Naive_ms": paired_t_df11(ms_rec["Freivalds_k10"], ms_rec["Naive_O3"]),
        "Freivalds_vs_Strassen_ms": paired_t_df11(ms_rec["Freivalds_k10"], ms_rec["Strassen_L16"]),
        "Freivalds_vs_RowSample_detect": paired_t_df11(detect_rec["Freivalds_k10"], detect_rec["RowSample_r4"]),
    }

    speedup_naive = summary["Naive_O3"]["mean_ms"] / summary["Freivalds_k10"]["mean_ms"]
    f_det = summary["Freivalds_k10"]["mean_detect_rate"]
    r_det = summary["RowSample_r4"]["mean_detect_rate"]
    if speedup_naive >= 5.0 and f_det >= 0.99 and tests["Freivalds_vs_Naive_ms"]["significant"]:
        verdict = "成立"
        reason = (f"Freivalds (k=10) achieves {speedup_naive:.1f}x speedup over Naive O(n^3) ({summary['Freivalds_k10']['mean_ms']:.2f}ms vs "
                  f"{summary['Naive_O3']['mean_ms']:.2f}ms) with {f_det*100:.1f}% fault detection vs RowSample's {r_det*100:.1f}%.")
    elif speedup_naive >= 2.0 and f_det >= 0.99:
        verdict = "部分成立"
        reason = f"Freivalds achieved {f_det*100:.1f}% detection but speedup ({speedup_naive:.1f}x) was below the 5x target."
    else:
        verdict = "已否证"
        reason = f"Freivalds failed speedup ({speedup_naive:.1f}x) or detection ({f_det*100:.1f}%) criteria."

    out = {"n": n, "k_rounds": k_rounds, "seeds": SEEDS, "summary": summary, "paired_t": tests, "verdict": verdict, "verdict_reason": reason}
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.4), dpi=160, constrained_layout=True)
    colors = ["#0284c7", "#ef4444", "#f59e0b", "#10b981"]
    ms_vals = [summary[m]["mean_ms"] for m in methods]
    b1 = axes[0].bar(methods, ms_vals, color=colors)
    axes[0].set_ylabel("Verification Runtime (ms, 64x64)")
    axes[0].set_title("Runtime Comparison (12 Seeds)")
    axes[0].grid(axis="y", alpha=0.3)
    for bar, val in zip(b1, ms_vals):
        axes[0].text(bar.get_x() + bar.get_width()/2, val + max(ms_vals)*0.03, f"{val:.2f}ms", ha="center", va="bottom", fontsize=8.5)
    axes[0].set_ylim(0, max(ms_vals) * 1.22)

    det_vals = [summary[m]["mean_detect_rate"] * 100 for m in methods]
    b2 = axes[1].bar(methods, det_vals, color=colors)
    axes[1].set_ylabel("Single-Entry Fault Detection (%)")
    axes[1].set_title("Adversarial Corruption Detection (120 Faults)")
    axes[1].grid(axis="y", alpha=0.3)
    for bar, val in zip(b2, det_vals):
        axes[1].text(bar.get_x() + bar.get_width()/2, val + 2.5, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.5)
    axes[1].set_ylim(0, 118)

    fig.suptitle("Matrix Multiplication Verification: Freivalds vs Naive, Strassen & Row-Sample", fontsize=11.5, fontweight="bold")
    fig.savefig(base / "benchmark_plot.png")
    plt.close(fig)

    print(f"PASS P15 verdict={verdict} | Freivalds={summary['Freivalds_k10']['mean_ms']:.2f}ms ({f_det*100:.1f}%) | Naive={summary['Naive_O3']['mean_ms']:.2f}ms | Strassen={summary['Strassen_L16']['mean_ms']:.2f}ms | RowSample={r_det*100:.1f}%")


if __name__ == "__main__":
    run_experiment()
