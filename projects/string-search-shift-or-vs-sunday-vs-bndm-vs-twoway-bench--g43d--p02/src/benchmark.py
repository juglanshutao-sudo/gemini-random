"""Single-threaded benchmark for P02 Exact String Matching algorithms."""
from __future__ import annotations

import os
for _env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_env] = "1"

import gc
import json
import random
import statistics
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
    # Plant 10 exact occurrences at deterministic offsets
    pat = "".join(rng.choice(alphabet) for _ in range(m))
    buf = list(text)
    step = max(m + 5, n // 12)
    for k in range(1, 11):
        pos = k * step
        if pos + m <= n:
            buf[pos : pos + m] = list(pat)
    return "".join(buf), pat


def time_matcher(fn, text: str, pattern: str, repeats: int = 5) -> Dict:
    m0, r0 = fn(text, pattern)
    times = []
    gc.collect()
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            m1, r1 = fn(text, pattern)
            t1 = time.perf_counter()
            assert m1 == m0
            times.append((t1 - t0) * 1000.0)
    finally:
        gc.enable()
    return {
        "matches": len(m0),
        "char_reads": r0,
        "reads_per_byte": round(r0 / len(text), 4),
        "median_ms": statistics.median(times),
    }


def run_benchmark() -> Dict:
    text_len = 80_000
    # Panel A: Varying pattern length m on DNA alphabet (sigma=4)
    m_values = [4, 8, 16, 32, 60]
    regime_m = []
    for m in m_values:
        text, pat = make_text_and_pattern(text_len, m, sigma=4, seed=5100 + m)
        row = {"m": m, "sigma": 4, "text_len": text_len, "matchers": {}}
        ref = None
        for name, fn in MATCHERS.items():
            res = time_matcher(fn, text, pat, repeats=5)
            row["matchers"][name] = res
            if ref is None:
                ref = res["matches"]
            else:
                assert res["matches"] == ref
        regime_m.append(row)

    # Panel B: Varying alphabet size sigma at fixed m=24
    sigma_values = [2, 4, 16, 64]
    regime_sigma = []
    for sig in sigma_values:
        text, pat = make_text_and_pattern(text_len, m=24, sigma=sig, seed=5200 + sig)
        row = {"m": 24, "sigma": sig, "text_len": text_len, "matchers": {}}
        ref = None
        for name, fn in MATCHERS.items():
            res = time_matcher(fn, text, pat, repeats=5)
            row["matchers"][name] = res
            if ref is None:
                ref = res["matches"]
            else:
                assert res["matches"] == ref
        regime_sigma.append(row)

    payload = {
        "benchmark": "P02 Exact String Matching (Single-Threaded)",
        "regime_m_dna": regime_m,
        "regime_sigma": regime_sigma,
    }
    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    plot_results(payload)
    return payload


def plot_results(payload: Dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.2), dpi=150)

    ms = [r["m"] for r in payload["regime_m_dna"]]
    for name in MATCHERS:
        ys = [r["matchers"][name]["median_ms"] for r in payload["regime_m_dna"]]
        ax1.plot(ms, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linewidth=2.2, markersize=6.5)
    ax1.set_yscale("log")
    ax1.set_title(r"Panel A: Pattern Length $m$ Scaling (DNA $|\Sigma|=4$, $n=80\mathrm{k}$)", fontsize=10.8, pad=10)
    ax1.set_xlabel(r"Pattern length $m$", fontsize=10)
    ax1.set_ylabel("Median Wall Time (ms, log scale)", fontsize=10)
    ax1.grid(True, which="both", linestyle="--", alpha=0.35)

    sigs = [r["sigma"] for r in payload["regime_sigma"]]
    for name in MATCHERS:
        ys = [r["matchers"][name]["reads_per_byte"] for r in payload["regime_sigma"]]
        ax2.plot(sigs, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linewidth=2.2, markersize=6.5)
    ax2.set_xscale("log", base=2)
    ax2.set_title(r"Panel B: Character Inspections per Byte vs $|\Sigma|$ ($m=24$)", fontsize=10.8, pad=10)
    ax2.set_xlabel(r"Alphabet size $|\Sigma|$ (log2 scale)", fontsize=10)
    ax2.set_ylabel("Character Reads / Text Byte", fontsize=10)
    ax2.grid(True, which="both", linestyle="--", alpha=0.35)

    handles, labels = ax1.get_legend_handles_labels()
    fig.suptitle("Bit-Parallel & Suffix-Shift Exact String Matching Benchmark", fontsize=13, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 0.915), fontsize=9.0)
    fig.subplots_adjust(top=0.79, bottom=0.13, left=0.08, right=0.97, wspace=0.25)
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    print("P02 benchmark complete:", len(res["regime_m_dna"]), "m,", len(res["regime_sigma"]), "sigma")
