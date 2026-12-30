#!/usr/bin/env python3
"""
Exploratory R&D Lab (Batch 21 P11):
Polynomial Evaluation Accuracy & Speed — Naive Power Sum vs Standard Horner
vs Compensated Horner (Graillat-Langlois-Louvet Error-Free Transformations)
near ill-conditioned high-multiplicity roots (x - 1)^d vs 80-digit Decimal oracle.
"""
import argparse
from decimal import Decimal, getcontext
import json
import math
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

getcontext().prec = 80

EN_VERDICT = {
    "成立": "Supported",
    "有条件成立": "Conditionally Supported",
    "部分成立": "Partially Supported",
    "已否证": "Falsified",
}


def two_sum(a: float, b: float):
    s = a + b
    v = s - a
    e = (a - (s - v)) + (b - v)
    return s, e


def split(a: float):
    c = 134217729.0 * a  # (2^27 + 1) * a
    hi = c - (c - a)
    lo = a - hi
    return hi, lo


def two_prod(a: float, b: float):
    p = a * b
    ah, al = split(a)
    bh, bl = split(b)
    err = ((ah * bh - p) + ah * bl + al * bh) + al * bl
    return p, err


def eval_naive(coeffs, x: float) -> float:
    """coeffs = [a_d, a_{d-1}, ..., a_0]"""
    d = len(coeffs) - 1
    total = 0.0
    for i, c in enumerate(coeffs):
        total += c * (x ** (d - i))
    return total


def eval_horner(coeffs, x: float) -> float:
    s = coeffs[0]
    for c in coeffs[1:]:
        s = s * x + c
    return s


def eval_compensated_horner(coeffs, x: float) -> float:
    """Graillat-Langlois-Louvet Compensated Horner via TwoProd & TwoSum EFT."""
    s = coeffs[0]
    c_err = 0.0
    for a in coeffs[1:]:
        p, pi = two_prod(s, x)
        s, sigma = two_sum(p, a)
        c_err = c_err * x + (pi + sigma)
    return s + c_err


def eval_decimal_oracle(coeffs, x: float) -> Decimal:
    xd = Decimal.from_float(x)
    s = Decimal.from_float(float(coeffs[0]))
    for c in coeffs[1:]:
        s = s * xd + Decimal.from_float(float(c))
    return s


def binomial_coeffs_x_minus_1(d: int):
    """Exact coefficients of (x - 1)^d from highest power to constant."""
    return [float(((-1) ** k) * math.comb(d, k)) for k in range(d + 1)]


def _iqr(xs):
    q = statistics.quantiles(xs, n=4)
    return q[2] - q[0]


def self_test():
    # Exactness on well-conditioned polynomial 2x^3 - 3x^2 + 5x - 7 at x=2.5
    coeffs = [2.0, -3.0, 5.0, -7.0]
    x = 2.5
    exact = float(eval_decimal_oracle(coeffs, x))
    assert abs(eval_naive(coeffs, x) - exact) < 1e-12
    assert abs(eval_horner(coeffs, x) - exact) < 1e-12
    assert abs(eval_compensated_horner(coeffs, x) - exact) < 1e-14
    # Near ill-conditioned root (x-1)^7 at x=1.002
    c7 = binomial_coeffs_x_minus_1(7)
    ref = eval_decimal_oracle(c7, 1.002)
    err_h = abs(Decimal.from_float(eval_horner(c7, 1.002)) - ref) / abs(ref)
    err_c = abs(Decimal.from_float(eval_compensated_horner(c7, 1.002)) - ref) / abs(ref)
    assert err_c < err_h * Decimal("1e-4"), f"Expected CompHorner much more accurate: {err_c} vs {err_h}"
    print(json.dumps({"self_test": "PASS", "d7_horner_rel_err": float(err_h), "d7_comp_rel_err": float(err_c)}))


def run_benchmark(out_dir: Path):
    seeds = list(range(501, 513))  # 12 seeds
    degrees = [5, 7, 9]
    repeats = 4000
    summary = {}
    raw_err = {}
    raw_us = {}

    for d in degrees:
        coeffs = binomial_coeffs_x_minus_1(d)
        e_naive, e_horner, e_comp = [], [], []
        t_naive, t_horner, t_comp = [], [], []

        for s in seeds:
            rng = random.Random(s + d * 100)
            eps = rng.uniform(0.0008, 0.0035)
            x = 1.0 + eps
            ref = eval_decimal_oracle(coeffs, x)
            abs_ref = abs(ref)

            def rel_err(val):
                r = abs(Decimal.from_float(val) - ref) / abs_ref
                return max(float(r), 1e-32)

            e_naive.append(rel_err(eval_naive(coeffs, x)))
            e_horner.append(rel_err(eval_horner(coeffs, x)))
            e_comp.append(rel_err(eval_compensated_horner(coeffs, x)))

            order = ["naive", "horner", "comp"]
            rng.shuffle(order)
            for alg in order:
                t0 = time.perf_counter()
                if alg == "naive":
                    for _ in range(repeats):
                        eval_naive(coeffs, x)
                    t_naive.append((time.perf_counter() - t0) * 1e6 / repeats)
                elif alg == "horner":
                    for _ in range(repeats):
                        eval_horner(coeffs, x)
                    t_horner.append((time.perf_counter() - t0) * 1e6 / repeats)
                else:
                    for _ in range(repeats):
                        eval_compensated_horner(coeffs, x)
                    t_comp.append((time.perf_counter() - t0) * 1e6 / repeats)

        k = f"deg_{d}"
        med_eh = statistics.median(e_horner)
        med_ec = statistics.median(e_comp)
        med_th = statistics.median(t_horner)
        med_tc = statistics.median(t_comp)
        summary[k] = {
            "degree": d,
            "naive_median_rel_err": float(f"{statistics.median(e_naive):.3e}"),
            "horner_median_rel_err": float(f"{med_eh:.3e}"),
            "comp_median_rel_err": float(f"{med_ec:.3e}"),
            "accuracy_gain_factor": float(f"{med_eh / max(med_ec, 1e-32):.3e}"),
            "naive_median_us": round(statistics.median(t_naive), 3),
            "horner_median_us": round(med_th, 3),
            "horner_iqr_us": round(_iqr(t_horner), 3),
            "comp_median_us": round(med_tc, 3),
            "comp_iqr_us": round(_iqr(t_comp), 3),
            "comp_over_horner_time_ratio": round(med_tc / max(med_th, 1e-9), 2),
        }
        raw_err[k] = {"naive": e_naive, "horner": e_horner, "comp": e_comp}
        raw_us[k] = {"naive": [round(v, 3) for v in t_naive], "horner": [round(v, 3) for v in t_horner], "comp": [round(v, 3) for v in t_comp]}

    d9 = summary["deg_9"]
    h1_pass = d9["accuracy_gain_factor"] >= 1e6
    h2_pass = d9["comp_over_horner_time_ratio"] <= 8.0

    if h1_pass and h2_pass:
        verdict = "成立"
    elif h1_pass or h2_pass:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    results = {
        "experiment": "Polynomial Evaluation near Ill-Conditioned Root (x-1)^d: Naive vs Horner vs Compensated Horner (EFT)",
        "seeds": seeds,
        "preregistered_hypotheses": {
            "H1": "At degree d=9 near x=1, Compensated Horner reduces median relative error by >=1e6x vs Standard Horner.",
            "H2": "At degree d=9 in CPython, Compensated Horner runtime overhead stays <=8.0x vs Standard Horner.",
        },
        "checks": {
            "H1_pass": h1_pass,
            "H2_pass": h2_pass,
            "d9_accuracy_gain": d9["accuracy_gain_factor"],
            "d9_time_overhead": d9["comp_over_horner_time_ratio"],
        },
        "verdict": verdict,
        "summary": summary,
        "raw_us": raw_us,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=160)
    x = [0, 1, 2]
    xlabels = ["(x - 1)^5", "(x - 1)^7", "(x - 1)^9"]
    w = 0.25

    ax = axes[0]
    b1 = ax.bar([i - w for i in x], [summary[f"deg_{d}"]["naive_median_rel_err"] for d in degrees], w, label="Naive Power Sum", color="#ef4444")
    b2 = ax.bar(x, [summary[f"deg_{d}"]["horner_median_rel_err"] for d in degrees], w, label="Standard Horner", color="#f59e0b")
    b3 = ax.bar([i + w for i in x], [summary[f"deg_{d}"]["comp_median_rel_err"] for d in degrees], w, label="Compensated Horner (EFT)", color="#10b981")
    ax.set_yscale("log")
    ax.set_ylabel("Median Relative Error vs 80-Digit Oracle (log)")
    ax.set_title("Catastrophic Cancellation near Multiple Root x = 1")
    ax.set_xticks(x)
    ax.set_xticklabels(xlabels, fontsize=9.5)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(fontsize=8.5)
    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.1e}", (bar.get_x() + bar.get_width()/2, h), ha="center", va="bottom", fontsize=7, xytext=(0, 3), textcoords="offset points")

    ax2 = axes[1]
    t1 = ax2.bar([i - w for i in x], [summary[f"deg_{d}"]["naive_median_us"] for d in degrees], w, label="Naive Power Sum", color="#ef4444")
    t2 = ax2.bar(x, [summary[f"deg_{d}"]["horner_median_us"] for d in degrees], w, label="Standard Horner", color="#f59e0b")
    t3 = ax2.bar([i + w for i in x], [summary[f"deg_{d}"]["comp_median_us"] for d in degrees], w, label="Compensated Horner (EFT)", color="#10b981")
    ax2.set_ylabel("Median Runtime per Evaluation (us)")
    ax2.set_title("CPython Evaluation Overhead (12 Seeds)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(xlabels, fontsize=9.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(fontsize=8.5)
    for bars in (t1, t2, t3):
        for bar in bars:
            h = bar.get_height()
            ax2.annotate(f"{h:.2f}", (bar.get_x() + bar.get_width()/2, h), ha="center", va="bottom", fontsize=7.5, xytext=(0, 3), textcoords="offset points")

    fig.suptitle(f"Compensated Horner EFT Precision vs Overhead Lab — Verdict: {EN_VERDICT.get(verdict, verdict)}", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps({"verdict": verdict, "checks": results["checks"], "summary": summary}, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        run_benchmark(Path(__file__).resolve().parent)


if __name__ == "__main__":
    main()
