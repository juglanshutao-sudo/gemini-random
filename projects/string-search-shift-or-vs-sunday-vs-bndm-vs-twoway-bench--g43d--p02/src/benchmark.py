"""Single-threaded V2 benchmark for P02 Exact String Matching (multi-seed IQR & occlusion fix)."""
from __future__ import annotations

import os
for _env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_env] = "1"

import gc
import json
import platform
import random
import statistics
import sys
import time
from pathlib import Path
from typing import Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    from src.algorithms import MATCHERS
except ImportError:
    from algorithms import MATCHERS

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DATA_DIR.mkdir(exist_ok=True)
ASSETS_DIR.mkdir(exist_ok=True)

PALETTE = {
    "Shift-Or (Bitap)": "#0072B2",
    "Sunday (Quick Search)": "#E69F00",
    "BNDM (Bit-Parallel)": "#009E73",
    "Two-Way (Crochemore-Perrin)": "#CC79A7",
}
MARKERS = {
    "Shift-Or (Bitap)": "o",
    "Sunday (Quick Search)": "s",
    "BNDM (Bit-Parallel)": "^",
    "Two-Way (Crochemore-Perrin)": "D",
}


def make_text_and_pattern(n: int, m: int, sigma: int, seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    alphabet = [chr(33 + i) for i in range(sigma)]
    text = "".join(rng.choice(alphabet) for _ in range(n))
    pat = "".join(rng.choice(alphabet) for _ in range(m))
    buf = list(text)
    step = max(m + 5, n // 12)
    for k in range(1, 11):
        pos = k * step
        if pos + m <= n:
            buf[pos : pos + m] = list(pat)
    return "".join(buf), pat


def time_matcher_multi_seed(fn, pairs, repeats: int = 3) -> Dict:
    times = []
    reads_ratios = []
    match_counts = []
    gc.collect()
    gc.disable()
    try:
        for text, pat in pairs:
            m0, r0 = fn(text, pat)
            reads_ratios.append(r0 / len(text))
            match_counts.append(len(m0))
            for _ in range(repeats):
                t0 = time.perf_counter()
                m1, _ = fn(text, pat)
                t1 = time.perf_counter()
                assert m1 == m0
                times.append((t1 - t0) * 1000.0)
    finally:
        gc.enable()
    times.sort()
    q1 = times[len(times) // 4]
    q3 = times[(3 * len(times)) // 4]
    return {
        "median_matches": int(statistics.median(match_counts)),
        "reads_per_byte": round(statistics.mean(reads_ratios), 4),
        "median_ms": round(statistics.median(times), 4),
        "p25_ms": round(q1, 4),
        "p75_ms": round(q3, 4),
        "iqr_ms": round(q3 - q1, 4),
        "min_ms": round(times[0], 4),
        "max_ms": round(times[-1], 4),
    }


def run_benchmark() -> Dict:
    text_len = 80_000
    m_values = [4, 8, 16, 32, 60]
    regime_m = []
    for m in m_values:
        pairs = [make_text_and_pattern(text_len, m, sigma=4, seed=5100 + m * 10 + s) for s in range(3)]
        row = {"m": m, "sigma": 4, "text_len": text_len, "matchers": {}}
        for name, fn in MATCHERS.items():
            row["matchers"][name] = time_matcher_multi_seed(fn, pairs, repeats=3)
        regime_m.append(row)

    sigma_values = [2, 4, 16, 64]
    regime_sigma = []
    for sig in sigma_values:
        pairs = [make_text_and_pattern(text_len, m=24, sigma=sig, seed=5200 + sig * 10 + s) for s in range(3)]
        row = {"m": 24, "sigma": sig, "text_len": text_len, "matchers": {}}
        for name, fn in MATCHERS.items():
            row["matchers"][name] = time_matcher_multi_seed(fn, pairs, repeats=3)
        regime_sigma.append(row)

    payload = {
        "benchmark": "P02 Exact String Matching (V2 Multi-Seed Single-Threaded)",
        "env": {"python": sys.version.split()[0], "platform": platform.platform()},
        "regime_m_dna": regime_m,
        "regime_sigma": regime_sigma,
    }
    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    plot_results(payload)
    return payload


def plot_results(payload: Dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.3), dpi=150)

    ms = [r["m"] for r in payload["regime_m_dna"]]
    for name in MATCHERS:
        ys = [r["matchers"][name]["median_ms"] for r in payload["regime_m_dna"]]
        lo = [r["matchers"][name]["p25_ms"] for r in payload["regime_m_dna"]]
        hi = [r["matchers"][name]["p75_ms"] for r in payload["regime_m_dna"]]
        ax1.plot(ms, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linewidth=2.2, markersize=6.5)
        ax1.fill_between(ms, lo, hi, color=PALETTE[name], alpha=0.14)
    ax1.set_xticks(ms)
    ax1.set_yscale("log")
    ax1.set_title(r"Panel A: Pattern Length $m$ Scaling (DNA $|\Sigma|=4$, 3 Seeds)", fontsize=10.6, pad=10)
    ax1.set_xlabel(r"Pattern length $m$", fontsize=10)
    ax1.set_ylabel("Median Wall Time (ms, log scale)", fontsize=10)
    ax1.grid(True, which="both", linestyle="--", alpha=0.35)

    sigs = [r["sigma"] for r in payload["regime_sigma"]]
    for name in MATCHERS:
        ys = [r["matchers"][name]["reads_per_byte"] for r in payload["regime_sigma"]]
        ls = "--" if name == "Two-Way (Crochemore-Perrin)" else "-"
        mfc = "white" if name == "Two-Way (Crochemore-Perrin)" else PALETTE[name]
        zo = 4 if name == "Two-Way (Crochemore-Perrin)" else 3
        ax2.plot(sigs, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linestyle=ls,
                 markerfacecolor=mfc, markeredgewidth=1.8, linewidth=2.2, markersize=6.5, zorder=zo)
    ax2.set_xscale("log", base=2)
    ax2.annotate(r"Shift-Or = 1.00 (overlaps Two-Way for $|\Sigma|\geq 4$)",
                 xy=(16, 1.0), xytext=(4.8, 1.18),
                 arrowprops=dict(arrowstyle="->", color="#444444", lw=1.0),
                 fontsize=8.5, color="#333333")
    ax2.set_title(r"Panel B: Mean Character Reads / Byte vs $|\Sigma|$ ($m=24$)", fontsize=10.6, pad=10)
    ax2.set_xlabel(r"Alphabet size $|\Sigma|$ (log2 scale)", fontsize=10)
    ax2.set_ylabel("Character Reads / Text Byte", fontsize=10)
    ax2.grid(True, which="both", linestyle="--", alpha=0.35)

    handles, labels = ax1.get_legend_handles_labels()
    fig.suptitle("Bit-Parallel & Suffix-Shift Exact String Matching Benchmark (V2)", fontsize=12.8, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 0.915), fontsize=9.0)
    fig.subplots_adjust(top=0.79, bottom=0.13, left=0.08, right=0.97, wspace=0.25)
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
    print("P02 V2 benchmark complete.")
