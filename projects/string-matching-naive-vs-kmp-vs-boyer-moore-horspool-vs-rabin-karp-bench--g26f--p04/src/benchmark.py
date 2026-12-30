"""V2 Benchmark: Naive vs KMP vs BMH vs Rabin-Karp (incl. true BMH worst-case + true median/IQR)."""
from __future__ import annotations
import json
import pathlib
import random
import statistics
import time
from typing import Dict, List
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .methods import search_bmh, search_kmp, search_naive, search_rabin_karp


def _make_workload(regime: str, n: int, m: int, seed: int):
    rng = random.Random(seed)
    if regime == "english_26":
        alpha = "abcdefghijklmnopqrstuvwxyz"
        text = "".join(rng.choice(alpha) for _ in range(n))
        pat = text[n // 2 : n // 2 + m]
    elif regime == "dna_4":
        alpha = "ACGT"
        text = "".join(rng.choice(alpha) for _ in range(n))
        pat = text[n // 3 : n // 3 + m]
    elif regime == "binary_2":
        alpha = "01"
        text = "".join(rng.choice(alpha) for _ in range(n))
        pat = text[n // 4 : n // 4 + m]
    elif regime == "adv_naive_worst":
        text = "a" * n
        pat = "a" * (m - 1) + "b"
    elif regime == "adv_bmh_worst":
        text = "a" * n
        pat = "b" + "a" * (m - 1)
    else:
        raise ValueError(regime)
    return text, pat


def _time_ms(fn, text: str, pat: str, repeats: int = 9) -> Dict[str, float]:
    fn(text, pat)  # warmup
    samples = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn(text, pat)
        samples.append((time.perf_counter() - t0) * 1000.0)
    q1, q3 = float(np.percentile(samples, 25)), float(np.percentile(samples, 75))
    return {"median_ms": round(float(statistics.median(samples)), 4), "iqr_ms": round(q3 - q1, 4)}


def run_benchmark(out_dir: pathlib.Path) -> Dict:
    algos = {
        "naive": search_naive,
        "kmp": search_kmp,
        "bmh": search_bmh,
        "rabin_karp": search_rabin_karp,
    }
    regimes = ["english_26", "dna_4", "binary_2", "adv_naive_worst", "adv_bmh_worst"]
    n_len = 20000
    m_fixed = 32
    repeats = 9

    regime_results: Dict[str, Dict] = {}
    for reg in regimes:
        text, pat = _make_workload(reg, n_len, m_fixed, seed=260401)
        ref_matches = None
        regime_results[reg] = {}
        for name, fn in algos.items():
            matches, cmps = fn(text, pat)
            if ref_matches is None:
                ref_matches = matches
            else:
                assert matches == ref_matches, f"Mismatch on {reg}/{name}"
            t = _time_ms(fn, text, pat, repeats=repeats)
            regime_results[reg][name] = {
                "matches": len(matches),
                "char_comparisons": cmps,
                "char_cmp_per_char": round(cmps / n_len, 4),
                "median_ms": t["median_ms"],
                "iqr_ms": t["iqr_ms"],
            }

    # Scaling across pattern lengths m on english_26 (true median & IQR!)
    m_values = [4, 8, 16, 32, 64, 128]
    m_scaling_med_ms: Dict[str, List[float]] = {k: [] for k in algos}
    m_scaling_iqr_ms: Dict[str, List[float]] = {k: [] for k in algos}
    for m in m_values:
        text, pat = _make_workload("english_26", n_len, m, seed=260450 + m)
        for name, fn in algos.items():
            t = _time_ms(fn, text, pat, repeats=repeats)
            m_scaling_med_ms[name].append(t["median_ms"])
            m_scaling_iqr_ms[name].append(t["iqr_ms"])

    metrics = {
        "n_len": n_len,
        "m_fixed": m_fixed,
        "repeats": repeats,
        "regimes": regime_results,
        "m_values": m_values,
        "m_scaling_median_ms": m_scaling_med_ms,
        "m_scaling_iqr_ms": m_scaling_iqr_ms,
    }
    (out_dir / "data").mkdir(parents=True, exist_ok=True)
    (out_dir / "assets").mkdir(parents=True, exist_ok=True)
    (out_dir / "data" / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    # 2-panel figure: Panel A = True wall-clock median runtime (log scale, ±IQR) across all 5 regimes including BMH worst-case!
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.4), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    palette = {"naive": "#d9534f", "kmp": "#0275d8", "bmh": "#16a085", "rabin_karp": "#9b59b6"}
    labels = {"naive": "Naive", "kmp": "KMP", "bmh": "Boyer-Moore-Horspool", "rabin_karp": "Rabin-Karp"}
    rlabels = ["English\n(|Σ|=26)", "DNA\n(|Σ|=4)", "Binary\n(|Σ|=2)", "Adv Naive\n(a..ab)", "Adv BMH\n(ba..a)"]

    x = np.arange(len(regimes))
    w = 0.2
    for idx, k in enumerate(["naive", "kmp", "bmh", "rabin_karp"]):
        vals = [regime_results[r][k]["median_ms"] for r in regimes]
        iqrs = [regime_results[r][k]["iqr_ms"] for r in regimes]
        ax1.bar(x + (idx - 1.5) * w, vals, width=w, yerr=iqrs, capsize=2, color=palette[k], label=labels[k])
    ax1.set_yscale("log")
    ax1.set_xticks(x)
    ax1.set_xticklabels(rlabels, fontsize=8.5)
    ax1.set_ylabel("Median wall-clock runtime (ms, log, ±IQR)", fontsize=9.5)
    ax1.set_title(f"A. End-to-End Runtime Across 5 Regimes (n={n_len:,}, m={m_fixed}, {repeats} runs)", fontsize=10, fontweight="bold")
    ax1.grid(True, which="both", axis="y", alpha=0.25)
    ax1.legend(fontsize=8.2, loc="upper left")

    for k in ["naive", "kmp", "bmh", "rabin_karp"]:
        ax2.errorbar(
            m_values, m_scaling_med_ms[k], yerr=m_scaling_iqr_ms[k],
            fmt="o-", lw=2.1, ms=5.5, capsize=3, color=palette[k], label=labels[k],
        )
    ax2.set_title(f"B. Median Runtime vs Pattern Length m (English |Σ|=26, {repeats} runs)", fontsize=10, fontweight="bold")
    ax2.set_xlabel("Pattern length m", fontsize=9.5)
    ax2.set_ylabel("Median runtime (ms, ±IQR)", fontsize=9.5)
    ax2.set_ylim(0, max(m_scaling_med_ms["rabin_karp"]) * 1.25)
    ax2.grid(True, alpha=0.25)
    ax2.legend(fontsize=8.2, loc="center right")

    fig.suptitle("Exact String Matching: Naive vs KMP vs Boyer-Moore-Horspool vs Rabin-Karp", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    return metrics


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parents[1]
    res = run_benchmark(root)
    print(json.dumps(res["regimes"]["adv_bmh_worst"], indent=2))
