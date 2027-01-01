#!/usr/bin/env python3
"""Batch 96 P12 Exploratory Lab: Two-Sample Paired Wald SPRT vs Fixed-Sample, Pocock, O'Brien-Fleming A/B Testing."""
from __future__ import annotations
import json
import math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))
P0 = 0.10
P1 = 0.125
ALPHA = 0.05
BETA = 0.10
T_CRIT_DF11 = 2.201

# One-sided fixed-sample size per arm for z_alpha=1.64485, z_beta=1.28155
Z_ALPHA = 1.6448536269514722
Z_BETA = 1.2815515655446004
N_FIXED = int(math.ceil((Z_ALPHA * math.sqrt(2 * P0 * (1 - P0)) + Z_BETA * math.sqrt(P0 * (1 - P0) + P1 * (1 - P1))) ** 2 / ((P1 - P0) ** 2)))
POCOCK_Z = [2.122] * 5
OBF_Z = [1.678 * math.sqrt(5 / k) for k in range(1, 6)]
SPRT_A = math.log((1 - BETA) / ALPHA)
SPRT_B = math.log(BETA / (1 - ALPHA))

# True two-sample discordant-pair (McNemar-Wald) SPRT LLR increments:
# Conditional on a discordant pair (t_i != c_i),
#   Under H0 (p_t = p_c): P(t=1, c=0 | discordant) = 0.5
#   Under H1 (p_t = P1, p_c = P0): p_d = P1*(1-P0) / [P1*(1-P0) + P0*(1-P1)]
# Concordant pairs (0,0) and (1,1) contribute 0 to LLR (no nuisance-parameter assumption on P0).
P_DISC_H1 = (P1 * (1 - P0)) / (P1 * (1 - P0) + P0 * (1 - P1))
LLR_POS = math.log(2.0 * P_DISC_H1)          # t=1, c=0
LLR_NEG = math.log(2.0 * (1.0 - P_DISC_H1))  # t=0, c=1


def paired_t_stat(a: list[float], b: list[float]) -> dict[str, float]:
    diff = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    t_val = mean_d / (sd_d / math.sqrt(len(diff))) if sd_d > 1e-12 else 0.0
    return {"mean_diff": round(mean_d, 4), "sd_diff": round(sd_d, 4), "t_stat": round(t_val, 4), "significant": abs(t_val) > T_CRIT_DF11}


def run_seed(rng: np.random.Generator, true_p1: float, n_trials: int = 160) -> dict[str, dict[str, float]]:
    # Shared CRN streams up to max_sprt pairs per arm so Fixed, Pocock-5, OBF-5, and Two-Sample Wald-SPRT
    # observe the exact same paired data stream (first N_FIXED pairs shared identically).
    max_sprt = int(2.5 * N_FIXED)
    res = {m: {"reject": 0, "n_sum": 0} for m in ["Fixed", "Pocock-5", "OBF-5", "Wald-SPRT"]}
    looks = [int(N_FIXED * k / 5) for k in range(1, 6)]

    for _ in range(n_trials):
        c_full = rng.binomial(1, P0, size=max_sprt)
        t_full = rng.binomial(1, true_p1, size=max_sprt)
        c_arm = c_full[:N_FIXED]
        t_arm = t_full[:N_FIXED]

        # 1. Fixed-sample two-proportion z-test
        p_hat = (int(c_arm.sum()) + int(t_arm.sum())) / (2 * N_FIXED)
        se = math.sqrt(max(1e-9, 2 * p_hat * (1 - p_hat) / N_FIXED))
        z_fix = (float(t_arm.mean()) - float(c_arm.mean())) / se
        res["Fixed"]["reject"] += int(z_fix > Z_ALPHA)
        res["Fixed"]["n_sum"] += N_FIXED

        # 2 & 3. Group Sequential Pocock-5 & O'Brien-Fleming-5
        for name, z_bounds in [("Pocock-5", POCOCK_Z), ("OBF-5", OBF_Z)]:
            stopped = False
            for k_idx, n_k in enumerate(looks):
                c_s = int(c_arm[:n_k].sum())
                t_s = int(t_arm[:n_k].sum())
                p_k = (c_s + t_s) / (2 * n_k)
                se_k = math.sqrt(max(1e-9, 2 * p_k * (1 - p_k) / n_k))
                z_k = (t_s / n_k - c_s / n_k) / se_k
                if z_k > z_bounds[k_idx]:
                    res[name]["reject"] += 1
                    res[name]["n_sum"] += n_k
                    stopped = True
                    break
            if not stopped:
                res[name]["n_sum"] += N_FIXED

        # 4. True Two-Sample Discordant-Pair Wald SPRT on shared CRN stream
        diff_arr = t_full - c_full  # +1 if (t=1,c=0), -1 if (t=0,c=1), 0 if concordant
        llr_steps = np.where(diff_arr == 1, LLR_POS, np.where(diff_arr == -1, LLR_NEG, 0.0))
        cum_llr = np.cumsum(llr_steps)
        hit_a = np.where(cum_llr >= SPRT_A)[0]
        hit_b = np.where(cum_llr <= SPRT_B)[0]
        idx_a = int(hit_a[0]) if len(hit_a) > 0 else max_sprt
        idx_b = int(hit_b[0]) if len(hit_b) > 0 else max_sprt
        if idx_a < idx_b and idx_a < max_sprt:
            res["Wald-SPRT"]["reject"] += 1
            res["Wald-SPRT"]["n_sum"] += idx_a + 1
        elif idx_b < idx_a and idx_b < max_sprt:
            res["Wald-SPRT"]["n_sum"] += idx_b + 1
        else:
            # Truncated at max_sprt
            if cum_llr[-1] > 0:
                res["Wald-SPRT"]["reject"] += 1
            res["Wald-SPRT"]["n_sum"] += max_sprt

    return {m: {"reject_rate": v["reject"] / n_trials, "asn": v["n_sum"] / n_trials} for m, v in res.items()}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    methods = ["Fixed", "Pocock-5", "OBF-5", "Wald-SPRT"]
    h1_data = {m: {"power": [], "asn": []} for m in methods}
    h0_data = {m: {"type1": [], "asn": []} for m in methods}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        r1 = run_seed(rng, P1, n_trials=160)
        r0 = run_seed(rng, P0, n_trials=160)
        for m in methods:
            h1_data[m]["power"].append(r1[m]["reject_rate"])
            h1_data[m]["asn"].append(r1[m]["asn"])
            h0_data[m]["type1"].append(r0[m]["reject_rate"])
            h0_data[m]["asn"].append(r0[m]["asn"])

    summary = {}
    for m in methods:
        summary[m] = {
            "h1_power_mean": round(float(np.mean(h1_data[m]["power"])), 4),
            "h1_power_sd": round(float(np.std(h1_data[m]["power"], ddof=1)), 4),
            "h1_asn_mean": round(float(np.mean(h1_data[m]["asn"])), 1),
            "h1_asn_sd": round(float(np.std(h1_data[m]["asn"], ddof=1)), 1),
            "h0_type1_mean": round(float(np.mean(h0_data[m]["type1"])), 4),
            "h0_type1_sd": round(float(np.std(h0_data[m]["type1"], ddof=1)), 4),
            "h0_asn_mean": round(float(np.mean(h0_data[m]["asn"])), 1),
            "h0_asn_sd": round(float(np.std(h0_data[m]["asn"], ddof=1)), 1),
        }

    t_asn_h1 = paired_t_stat(h1_data["Fixed"]["asn"], h1_data["Wald-SPRT"]["asn"])
    t_asn_obf = paired_t_stat(h1_data["OBF-5"]["asn"], h1_data["Wald-SPRT"]["asn"])
    saving_pct = (summary["Fixed"]["h1_asn_mean"] - summary["Wald-SPRT"]["h1_asn_mean"]) / summary["Fixed"]["h1_asn_mean"] * 100.0
    if (
        saving_pct >= 35.0
        and t_asn_h1["significant"]
        and summary["Wald-SPRT"]["h0_type1_mean"] <= 0.055
        and summary["Wald-SPRT"]["h1_power_mean"] >= 0.88
    ):
        verdict = "成立"
    elif (
        saving_pct >= 20.0
        and t_asn_h1["significant"]
        and summary["Wald-SPRT"]["h0_type1_mean"] <= 0.055
        and summary["Wald-SPRT"]["h1_power_mean"] >= 0.85
    ):
        verdict = "部分成立"
    else:
        verdict = "已否证"

    results = {
        "batch": "20270101-gem-96t2",
        "project": "P12",
        "methodology": "True two-sample discordant-pair (McNemar-Wald) SPRT sharing CRN paired streams (c_i, t_i) with Fixed, Pocock-5, and OBF-5.",
        "hypothesis": "Two-sample Wald SPRT reduces Average Sample Number (ASN) by >= 35% vs Fixed-Sample z-test under H1 while maintaining Type-I error <= 0.055 and Power >= 0.88.",
        "n_fixed_per_arm": N_FIXED,
        "seeds": SEEDS,
        "summary": summary,
        "sprt_vs_fixed_asn_saving_pct": round(saving_pct, 2),
        "paired_t_tests_df11": {"fixed_minus_sprt_asn_h1": t_asn_h1, "obf_minus_sprt_asn_h1": t_asn_obf},
        "official_verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12.0, 5.0), constrained_layout=True)
    x = np.arange(len(methods))
    w = 0.34
    asn_h1 = [summary[m]["h1_asn_mean"] for m in methods]
    asn_h1_sd = [summary[m]["h1_asn_sd"] for m in methods]
    asn_h0 = [summary[m]["h0_asn_mean"] for m in methods]
    asn_h0_sd = [summary[m]["h0_asn_sd"] for m in methods]
    b1 = axes[0].bar(x - w/2, asn_h1, w, yerr=asn_h1_sd, capsize=3, label="ASN under H1 (lift)", color="#2563eb")
    b2 = axes[0].bar(x + w/2, asn_h0, w, yerr=asn_h0_sd, capsize=3, label="ASN under H0 (null)", color="#0ea5e9")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(methods, fontsize=9)
    axes[0].set_ylabel("Samples per Arm (ASN)")
    axes[0].set_title("Average Sample Number (Lower is Better)", fontsize=11, fontweight="bold")
    top_asn = max([a + s for a, s in zip(asn_h1 + asn_h0, asn_h1_sd + asn_h0_sd)])
    axes[0].set_ylim(0, top_asn * 1.24)
    axes[0].grid(axis="y", alpha=0.25)
    for rect, sd in zip(list(b1) + list(b2), asn_h1_sd + asn_h0_sd):
        axes[0].text(rect.get_x() + rect.get_width()/2, rect.get_height() + sd + 45, f"{rect.get_height():.0f}", ha="center", va="bottom", fontsize=8)
    axes[0].legend(fontsize=8.5, loc="upper right")

    pw = [summary[m]["h1_power_mean"] for m in methods]
    pw_sd = [summary[m]["h1_power_sd"] for m in methods]
    t1 = [summary[m]["h0_type1_mean"] for m in methods]
    t1_sd = [summary[m]["h0_type1_sd"] for m in methods]
    b3 = axes[1].bar(x - w/2, pw, w, yerr=pw_sd, capsize=3, label="Empirical Power (H1)", color="#16a34a")
    b4 = axes[1].bar(x + w/2, t1, w, yerr=t1_sd, capsize=3, label="Type-I Error (H0)", color="#ef4444")
    axes[1].axhline(ALPHA, color="#991b1b", linestyle="--", linewidth=1.1, label="alpha = 0.05")
    axes[1].axhline(0.90, color="#166534", linestyle=":", linewidth=1.1, label="Target Power = 0.90")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(methods, fontsize=9)
    axes[1].set_ylim(0, 1.24)
    axes[1].set_ylabel("Rate")
    axes[1].set_title("Power & Type-I Error Calibration", fontsize=11, fontweight="bold")
    axes[1].grid(axis="y", alpha=0.25)
    for rect, sd in zip(list(b3) + list(b4), pw_sd + t1_sd):
        axes[1].text(rect.get_x() + rect.get_width()/2, rect.get_height() + sd + 0.02, f"{rect.get_height():.3f}", ha="center", va="bottom", fontsize=8)
    axes[1].legend(fontsize=8, loc="upper center", ncol=2)

    EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
    en_verdict = EN_VERDICT.get(verdict, verdict)
    fig.suptitle(f"P12 Two-Sample Sequential A/B Testing (12 Seeds, N_fixed={N_FIXED}) — Verdict: {en_verdict}", fontsize=12, fontweight="bold")
    fig.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)
    print(f"P12 DONE: verdict={verdict}, saving={saving_pct:.1f}%, SPRT_ASN_H1={summary['Wald-SPRT']['h1_asn_mean']}, OBF_ASN_H1={summary['OBF-5']['h1_asn_mean']}, Power={summary['Wald-SPRT']['h1_power_mean']}, Type1={summary['Wald-SPRT']['h0_type1_mean']}, t={t_asn_h1['t_stat']}")


if __name__ == "__main__":
    main()
