#!/usr/bin/env python3
"""Exploratory R&D: Fast Walsh-Hadamard Transform (FWHT) vs DCT-II, Haar DWT, and Real-DOF-Matched rFFT
for Top-K (10%) energy compaction across 3 signal regimes (12 seeds, paired t-tests)."""
from __future__ import annotations
import json, math
from pathlib import Path
import numpy as np
from scipy.fft import dct, idct
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(11301, 11313))
N = 512
KEEP_K = 51  # ~10% real degrees of freedom
T_CRIT_11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def _assert_pow2(n: int, name: str) -> None:
    if n < 1 or (n & (n - 1)) != 0:
        raise ValueError(f"{name} requires power-of-2 length, got {n}")

def fwht_ortho(x: np.ndarray) -> np.ndarray:
    a = x.astype(float).copy()
    n = len(a)
    _assert_pow2(n, "fwht_ortho")
    h = 1
    while h < n:
        a_view = a.reshape(-1, 2 * h)
        u = a_view[:, :h].copy()
        v = a_view[:, h:].copy()
        a_view[:, :h] = u + v
        a_view[:, h:] = u - v
        h *= 2
    return a / math.sqrt(n)

def haar_dwt(x: np.ndarray) -> np.ndarray:
    a = x.astype(float).copy()
    n = len(a)
    _assert_pow2(n, "haar_dwt")
    out = np.empty_like(a)
    m = n
    inv_s2 = 1.0 / math.sqrt(2.0)
    while m > 1:
        half = m // 2
        ev = a[:m:2]
        od = a[1:m:2]
        out[half:m] = (ev - od) * inv_s2
        a[:half] = (ev + od) * inv_s2
        m = half
    out[0] = a[0]
    return out

def haar_idwt(c: np.ndarray) -> np.ndarray:
    a = c.astype(float).copy()
    n = len(a)
    _assert_pow2(n, "haar_idwt")
    inv_s2 = 1.0 / math.sqrt(2.0)
    m = 1
    while m < n:
        approx = a[:m].copy()
        detail = a[m:2*m].copy()
        a[0:2*m:2] = (approx + detail) * inv_s2
        a[1:2*m:2] = (approx - detail) * inv_s2
        m *= 2
    return a

def topk_rmse_real(x: np.ndarray, fwd, inv, k: int) -> float:
    c = fwd(x)
    idx = np.argsort(np.abs(c))[::-1][:k]
    c_kept = np.zeros_like(c)
    c_kept[idx] = c[idx]
    rec = inv(c_kept)
    return float(np.sqrt(np.mean((x - rec) ** 2)))

def topk_rfft_rmse(x: np.ndarray, k_real_dof: int) -> float:
    """Real-DOF-matched rFFT truncation: DC and Nyquist cost 1 real DOF; interior bins cost 2 real DOFs."""
    c = np.fft.rfft(x, norm="ortho")
    n_bins = len(c)
    # Energy contribution per bin: interior bins represent conjugate pairs (2 * |c[i]|^2)
    dofs = np.full(n_bins, 2, dtype=int)
    dofs[0] = 1
    if len(x) % 2 == 0:
        dofs[-1] = 1
    energy = (np.abs(c) ** 2) * dofs
    order = np.argsort(energy / dofs)[::-1]
    c_kept = np.zeros_like(c)
    used = 0
    for idx in order:
        cost = int(dofs[idx])
        if used + cost <= k_real_dof:
            c_kept[idx] = c[idx]
            used += cost
        if used >= k_real_dof:
            break
    rec = np.fft.irfft(c_kept, n=len(x), norm="ortho")
    return float(np.sqrt(np.mean((x - rec) ** 2)))

def gen_signal(regime: str, rng: np.random.Generator) -> np.ndarray:
    t = np.linspace(0, 1, N, endpoint=False)
    if regime == "walsh_dyadic_step":
        c = np.zeros(N)
        chosen = rng.choice(N // 4, size=14, replace=False)
        c[chosen] = rng.normal(0, 2.5, size=14)
        sig = fwht_ortho(c) + rng.normal(0, 0.08, size=N)
    elif regime == "binary_telegraph":
        sig = np.zeros(N)
        val = rng.choice([-1.0, 1.0])
        for i in range(N):
            if rng.random() < 0.03:
                val = rng.uniform(-2.0, 2.0)
            sig[i] = val
        sig += rng.normal(0, 0.08, size=N)
    else:  # smooth_ar1_sinusoid
        sig = (
            1.4 * np.cos(2 * np.pi * 3 * t + rng.uniform(0, 2 * np.pi))
            + 0.9 * np.sin(2 * np.pi * 7 * t + rng.uniform(0, 2 * np.pi))
            + 0.5 * np.cos(2 * np.pi * 13 * t + rng.uniform(0, 2 * np.pi))
        )
        ar = np.zeros(N)
        for i in range(1, N):
            ar[i] = 0.96 * ar[i - 1] + rng.normal(0, 0.12)
        sig += ar
    return sig / (np.std(sig) + 1e-12)

def paired_t(a: list[float], b: list[float]) -> tuple[float, float, bool]:
    d = np.array(a) - np.array(b)
    mean_d = float(np.mean(d))
    var_d = float(np.var(d, ddof=1))
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-12 else math.copysign(999.0, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / len(d))
    return mean_d, t_stat, abs(t_stat) > T_CRIT_11

def main() -> None:
    regimes = ["walsh_dyadic_step", "binary_telegraph", "smooth_ar1_sinusoid"]
    m_names = ["FWHT", "DCT-II", "Haar-DWT", "rFFT"]
    raw: dict[str, dict[str, list[float]]] = {r: {m: [] for m in m_names} for r in regimes}
    for r_idx, r in enumerate(regimes):
        for seed in SEEDS:
            rng = np.random.default_rng(seed + r_idx * 1000)
            sig = gen_signal(r, rng)
            raw[r]["FWHT"].append(topk_rmse_real(sig, fwht_ortho, fwht_ortho, KEEP_K))
            raw[r]["DCT-II"].append(topk_rmse_real(sig, lambda x: dct(x, norm="ortho"), lambda c: idct(c, norm="ortho"), KEEP_K))
            raw[r]["Haar-DWT"].append(topk_rmse_real(sig, haar_dwt, haar_idwt, KEEP_K))
            raw[r]["rFFT"].append(topk_rfft_rmse(sig, KEEP_K))

    summary: dict[str, dict] = {}
    wins = {}
    for r in regimes:
        means = {m: float(np.mean(raw[r][m])) for m in m_names}
        stds = {m: float(np.std(raw[r][m], ddof=1)) for m in m_names}
        tests = {}
        fwht_beats_all = True
        for base in ("DCT-II", "Haar-DWT", "rFFT"):
            md, ts, sig = paired_t(raw[r]["FWHT"], raw[r][base])
            tests[f"FWHT_vs_{base}"] = {"mean_diff_rmse": round(md, 5), "t_stat": round(ts, 3), "significant": sig, "fwht_better": bool(md < 0 and sig)}
            if not (md < 0 and sig):
                fwht_beats_all = False
        wins[r] = fwht_beats_all
        summary[r] = {"mean_rmse": {k: round(v, 5) for k, v in means.items()}, "std_rmse": {k: round(v, 5) for k, v in stds.items()}, "paired_t": tests, "fwht_best": fwht_beats_all}

    if all(wins.values()):
        verdict = "成立"
    elif wins["walsh_dyadic_step"] and not wins["smooth_ar1_sinusoid"]:
        verdict = "有条件成立"
    elif any(wins.values()):
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "project": "walsh-hadamard-vs-dct-haar-fft-energy-lab--gem113k0--p11",
        "seeds": len(SEEDS),
        "N": N,
        "keep_k_real_dof": KEEP_K,
        "t_crit_df11": T_CRIT_11,
        "verdict": verdict,
        "regimes": summary,
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), dpi=160)
    colors = ["#2563eb", "#059669", "#d97706", "#7c3aed"]
    titles = {
        "walsh_dyadic_step": "Regime A: Dyadic Walsh-Step",
        "binary_telegraph": "Regime B: Random Telegraph",
        "smooth_ar1_sinusoid": "Regime C: Smooth AR(1)+Sine",
    }
    for ax, r in zip(axes, regimes):
        ys = [summary[r]["mean_rmse"][m] for m in m_names]
        es = [summary[r]["std_rmse"][m] for m in m_names]
        bars = ax.bar(m_names, ys, yerr=es, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.7)
        ax.set_title(titles[r], fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Top-10% Real-DOF RMSE (lower=better)", fontsize=8.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ymax = max(y + e for y, e in zip(ys, es)) * 1.24 + 0.02
        ax.set_ylim(0, ymax)
        for b, y, e in zip(bars, ys, es):
            ax.text(b.get_x() + b.get_width() / 2, y + e + ymax * 0.025, f"{y:.3f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"P11: FWHT vs DCT-II / Haar-DWT / rFFT (N=512, 51 Real DOFs, 12 Seeds) — Verdict: {VERDICT_EN[verdict]}", fontsize=11.2, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(Path(__file__).with_name("benchmark_plot.png"), dpi=160)
    plt.close(fig)
    print(f"P11 DONE verdict={verdict} wins={wins}")

if __name__ == "__main__":
    main()
