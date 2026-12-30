"""Benchmark Naive vs KMP vs Boyer-Moore-Horspool vs Rabin-Karp across 4 regimes."""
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
    elif regime == "adversarial_periodic":
        text = "a" * n
        pat = "a" * (m - 1) + "b"
    else:
        raise ValueError(regime)
    return text, pat


def run_benchmark(out_dir: pathlib.Path) -> Dict:
    algos = {
        "naive": search_naive,
        "kmp": search_kmp,
        "bmh": search_bmh,
        "rabin_karp": search_rabin_karp,
    }
    regimes = ["english_26", "dna_4", "binary_2", "adversarial_periodic"]
    n_len = 20000
    m_fixed = 32

    regime_results: Dict[str, Dict] = {}
    for reg in regimes:
        text, pat = _make_workload(reg, n_len, m_fixed, seed=260401)
        ref_matches = None
        regime_results[reg] = {}
        for name, fn in algos.items():
            # Warmup
            matches, cmps = fn(text, pat)
            if ref_matches is None:
                ref_matches = matches
            else:
                assert matches == ref_matches, f"Mismatch on {reg}/{name}"
            times = []
            for _ in range(5):
                t0 = time.perf_counter()
                fn(text, pat)
                times.append((time.perf_counter() - t0) * 1000.0)
            regime_results[reg][name] = {
                "matches": len(matches),
                "comparisons": cmps,
                "cmp_per_char": round(cmps / n_len, 4),
                "median_ms": round(float(statistics.median(times)), 4),
            }

    # Scaling across pattern lengths m on english_26
    m_values = [4, 8, 16, 32, 64, 128]
    m_scaling_cmp: Dict[str, List[float]] = {k: [] for k in algos}
    m_scaling_ms: Dict[str, List[float]] = {k: [] for k in algos}
    for m in m_values:
        text, pat = _make_workload("english_26", n_len, m, seed=260450 + m)
        for name, fn in algos.items():
            _, cmps = fn(text, pat)
            t0 = time.perf_counter()
            for _ in range(5):
                fn(text, pat)
            dt = (time.perf_counter() - t0) * 1000.0 / 5.0
            m_scaling_cmp[name].append(round(cmps / n_len, 4))
            m_scaling_ms[name].append(round(dt, 4))

    metrics = {
        "n_len": n_len,
        "m_fixed": m_fixed,
        "regimes": regime_results,
        "m_values": m_values,
        "m_scaling_cmp_per_char": m_scaling_cmp,
        "m_scaling_ms": m_scaling_ms,
    }
    (out_dir / "data").mkdir(parents=True, exist_ok=True)
    (out_dir / "assets").mkdir(parents=True, exist_ok=True)
    (out_dir / "data" / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    # Plot 2-panel figure
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    palette = {"naive": "#d9534f", "kmp": "#0275d8", "bmh": "#16a085", "rabin_karp": "#9b59b6"}
    labels = {"naive": "Naive", "kmp": "KMP", "bmh": "Boyer-Moore-Horspool", "rabin_karp": "Rabin-Karp"}
    rlabels = ["English (|Σ|=26)", "DNA (|Σ|=4)", "Binary (|Σ|=2)", "Adversarial (a*n)"]

    x = np.arange(len(regimes))
    w = 0.2
    for idx, k in enumerate(["naive", "kmp", "bmh", "rabin_karp"]):
        vals = [max(regime_results[r][k]["cmp_per_char"], 1e-4) for r in regimes]
        ax1.bar(x + (idx - 1.5) * w, vals, width=w, color=palette[k], label=labels[k])
    ax1.set_yscale("log")
    ax1.set_xticks(x)
    ax1.set_xticklabels(rlabels, fontsize=9)
    ax1.set_ylabel("Character comparisons per text char (log)", fontsize=10)
    ax1.set_title("A. Comparisons/Char Across Regimes (n=20,000, m=32)", fontsize=10.5, fontweight="bold")
    ax1.grid(True, which="both", axis="y", alpha=0.25)
    ax1.legend(fontsize=8.5, loc="upper left")

    for k in ["naive", "kmp", "bmh", "rabin_karp"]:
        ax2.plot(m_values, m_scaling_ms[k], "o-", lw=2.1, ms=5.5, color=palette[k], label=labels[k])
    ax2.set_title("B. Median Runtime vs Pattern Length m (English |Σ|=26)", fontsize=10.5, fontweight="bold")
    ax2.set_xlabel("Pattern length m", fontsize=10)
    ax2.set_ylabel("Median runtime (ms)", fontsize=10)
    ax2.grid(True, alpha=0.25)
    ax2.legend(fontsize=8.5, loc="upper right")

    fig.suptitle("Exact String Matching: Naive vs KMP vs Boyer-Moore-Horspool vs Rabin-Karp", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    return metrics


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parents[1]
    res = run_benchmark(root)
    print(json.dumps(res["regimes"], indent=2))
