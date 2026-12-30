"""Run P03 String Search benchmark across English, DNA, and Periodic Adversarial workloads."""
from __future__ import annotations
import json
import pathlib
import random
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from string_search import search_naive, search_kmp, search_bmh, search_rabin_karp, search_two_way

RESULTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def make_workloads(n: int = 12000):
    rng = random.Random(42)
    eng_alpha = "etaoinshrdlcumwfgypbvkjxqz ETAOINSHRDLCUMWFGYPBVKJXQZ.,;:"
    eng_text = "".join(rng.choice(eng_alpha) for _ in range(n))
    dna_text = "".join(rng.choice("ACGT") for _ in range(n))
    adv_text = "a" * (n - 1) + "b"
    return {
        "english_prose": (eng_text, lambda m: eng_text[n // 2 : n // 2 + m]),
        "dna_4char": (dna_text, lambda m: dna_text[n // 2 : n // 2 + m]),
        "periodic_adversarial": (adv_text, lambda m: "a" * (m - 1) + "b"),
    }


def main():
    workloads = make_workloads(12000)
    algos = [
        ("Naive", search_naive),
        ("KMP", search_kmp),
        ("BMH", search_bmh),
        ("Rabin-Karp", search_rabin_karp),
        ("Two-Way", search_two_way),
    ]
    ms = [4, 8, 16, 32, 64]
    records = []
    for wname, (text, pat_fn) in workloads.items():
        for m in ms:
            pat = pat_fn(m)
            ref_matches = None
            for aname, afn in algos:
                matches, comps = afn(text, pat)
                if ref_matches is None:
                    ref_matches = matches
                else:
                    assert matches == ref_matches, f"Mismatch {aname} on {wname} m={m}"
                times = []
                for _ in range(5):
                    t0 = time.perf_counter()
                    afn(text, pat)
                    times.append((time.perf_counter() - t0) * 1000.0)
                records.append({
                    "workload": wname,
                    "algo": aname,
                    "m": m,
                    "n": len(text),
                    "matches": len(matches),
                    "comps": comps,
                    "comps_per_char": comps / len(text),
                    "time_ms_median": float(np.median(times)),
                })

    (RESULTS_DIR / "string_search_metrics.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")

    colors = {"Naive": "#e63946", "KMP": "#1d3557", "BMH": "#2a9d8f", "Rabin-Karp": "#f4a261", "Two-Way": "#8338ec"}
    markers = {"Naive": "^", "KMP": "o", "BMH": "s", "Rabin-Karp": "D", "Two-Way": "v"}

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160)
    fig.suptitle("Exact String Search Lab: Naive vs KMP vs BMH vs Rabin-Karp vs Crochemore-Perrin Two-Way (N=12,000)", fontsize=12.5, fontweight="bold", y=0.98)

    # Panel 1: English prose comps/char vs m
    ax = axes[0]
    for aname, _ in algos:
        sub = [r for r in records if r["workload"] == "english_prose" and r["algo"] == aname]
        ax.plot([r["m"] for r in sub], [r["comps_per_char"] for r in sub], color=colors[aname], marker=markers[aname], lw=2.0, label=aname)
    ax.set_title("English Prose (|Sigma|=57): Comps/Char", fontsize=11, fontweight="bold")
    ax.set_xlabel("Pattern Length m")
    ax.set_ylabel("Char Comparisons / Text Length")
    ax.set_xscale("log", base=2)
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=True, fontsize=8.5)

    # Panel 2: DNA 4-char comps/char vs m
    ax = axes[1]
    for aname, _ in algos:
        sub = [r for r in records if r["workload"] == "dna_4char" and r["algo"] == aname]
        ax.plot([r["m"] for r in sub], [r["comps_per_char"] for r in sub], color=colors[aname], marker=markers[aname], lw=2.0, label=aname)
    ax.set_title("DNA Alphabet (|Sigma|=4): Comps/Char", fontsize=11, fontweight="bold")
    ax.set_xlabel("Pattern Length m")
    ax.set_ylabel("Char Comparisons / Text Length")
    ax.set_xscale("log", base=2)
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=True, fontsize=8.5)

    # Panel 3: Adversarial periodic a^n b (log-y)
    ax = axes[2]
    for aname, _ in algos:
        sub = [r for r in records if r["workload"] == "periodic_adversarial" and r["algo"] == aname]
        ax.plot([r["m"] for r in sub], [max(r["comps_per_char"], 1e-3) for r in sub], color=colors[aname], marker=markers[aname], lw=2.0, label=aname)
    ax.set_title("Periodic Adversarial (a^n b): Worst-Case Blowup", fontsize=11, fontweight="bold")
    ax.set_xlabel("Pattern Length m")
    ax.set_ylabel("Char Comparisons / Text Length (log)")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=True, fontsize=8.5, loc="upper left")

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "string_search_benchmark.png", dpi=160)
    plt.close(fig)

    print("Saved P03 string search benchmark")
    for wname in workloads:
        print(f"--- {wname} (m=32) ---")
        for r in records:
            if r["workload"] == wname and r["m"] == 32:
                print(f"  {r['algo']:12s} comps/ch={r['comps_per_char']:6.3f} t={r['time_ms_median']:.2f}ms")


if __name__ == "__main__":
    main()
