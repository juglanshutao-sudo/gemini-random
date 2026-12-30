"""Run P03 String Search V2 benchmark including BMH adversarial (b a^(m-1) in a^n) and runtime panel."""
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
    # Zipf-weighted English-like letter distribution
    eng_pool = "eeeeeeeeeeeeetttttttttaaaaaaaaaooooooooiiiiiiinnnnnnnssssssrrrrrrhhhhhhddddllllccccuuuummmmwwffggyyppbbvvkkjxqz      "
    eng_text = "".join(rng.choice(eng_pool) for _ in range(n))
    dna_text = "".join(rng.choice("ACGT") for _ in range(n))
    # True BMH + Naive adversarial worst case: text="a"*n, pat="b"+"a"*(m-1) (BMH matches m-1 'a's, shifts by 1!)
    bmh_adv_text = "a" * n
    return {
        "english_weighted": (eng_text, lambda m: eng_text[n // 2 : n // 2 + m]),
        "dna_4char": (dna_text, lambda m: dna_text[n // 2 : n // 2 + m]),
        "bmh_adversarial": (bmh_adv_text, lambda m: "b" + "a" * (m - 1)),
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
                matches, ops = afn(text, pat)
                if ref_matches is None:
                    ref_matches = matches
                else:
                    assert matches == ref_matches, f"Mismatch {aname} on {wname} m={m}"
                times = []
                for _ in range(7):
                    t0 = time.perf_counter()
                    afn(text, pat)
                    times.append((time.perf_counter() - t0) * 1000.0)
                records.append({
                    "workload": wname,
                    "algo": aname,
                    "m": m,
                    "n": len(text),
                    "matches": len(matches),
                    "ops": ops,
                    "ops_per_char": ops / len(text),
                    "time_ms_median": float(np.median(times)),
                    "time_ms_iqr": float(np.percentile(times, 75) - np.percentile(times, 25)),
                })

    (RESULTS_DIR / "string_search_metrics.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")

    colors = {"Naive": "#e63946", "KMP": "#1d3557", "BMH": "#2a9d8f", "Rabin-Karp": "#f4a261", "Two-Way": "#8338ec"}
    markers = {"Naive": "^", "KMP": "o", "BMH": "s", "Rabin-Karp": "D", "Two-Way": "v"}
    lstyles = {"Naive": "--", "KMP": "-", "BMH": "-", "Rabin-Karp": "-.", "Two-Way": ":"}

    fig, axes = plt.subplots(1, 3, figsize=(16.8, 5.4), dpi=160)
    fig.suptitle("Exact String Search Lab (V2): Naive vs KMP vs BMH vs Rabin-Karp vs Two-Way (N=12,000)", fontsize=12.8, fontweight="bold", y=0.98)

    # Panel 1: English-weighted ops/char vs m
    ax = axes[0]
    for aname, _ in algos:
        sub = [r for r in records if r["workload"] == "english_weighted" and r["algo"] == aname]
        ax.plot([r["m"] for r in sub], [r["ops_per_char"] for r in sub], color=colors[aname], marker=markers[aname], ls=lstyles[aname], lw=2.1, label=aname)
    ax.set_title("Weighted English Text: Ops/Char", fontsize=11, fontweight="bold")
    ax.set_xlabel("Pattern Length m (log2)")
    ax.set_ylabel("Search Ops / Text Length")
    ax.set_xscale("log", base=2)
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=True, fontsize=8.3, loc="center right")

    # Panel 2: BMH Adversarial (b a^(m-1) in a^n) — BMH explodes to O(nm)!
    ax = axes[1]
    for aname, _ in algos:
        sub = [r for r in records if r["workload"] == "bmh_adversarial" and r["algo"] == aname]
        ax.plot([r["m"] for r in sub], [r["ops_per_char"] for r in sub], color=colors[aname], marker=markers[aname], ls=lstyles[aname], lw=2.1, label=aname)
    ax.set_title("BMH Adversarial (b a^(m-1) in a^n):\nBMH O(nm) Blowup vs Linear KMP/Two-Way", fontsize=10.3, fontweight="bold")
    ax.set_xlabel("Pattern Length m (log2)")
    ax.set_ylabel("Search Ops / Text Length (log)")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_ylim(0.5, 120)
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=True, fontsize=8.2, loc="upper left")

    # Panel 3: Wall-Clock Median Runtime at m=32 across all 3 workloads
    ax = axes[2]
    wnames = ["english_weighted", "dna_4char", "bmh_adversarial"]
    wlabels = ["English\n(m=32)", "DNA 4-char\n(m=32)", "BMH Adv\n(m=32)"]
    x = np.arange(len(wnames))
    bw = 0.16
    for i, (aname, _) in enumerate(algos):
        ts = [next(r["time_ms_median"] for r in records if r["workload"] == w and r["m"] == 32 and r["algo"] == aname) for w in wnames]
        ax.bar(x + (i - 2) * bw, ts, bw, color=colors[aname], label=aname, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(wlabels, fontsize=9)
    ax.set_yscale("log")
    ax.set_ylabel("Warmed Median Runtime (ms, log)")
    ax.set_title("Wall-Clock Runtime Comparison (m=32)", fontsize=11, fontweight="bold")
    ax.grid(axis="y", which="both", alpha=0.25)
    ax.legend(frameon=True, fontsize=8.0, loc="upper left")

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "string_search_benchmark.png", dpi=160)
    plt.close(fig)

    print("Saved P03 V2 string search benchmark")
    for wname in workloads:
        print(f"--- {wname} (m=32) ---")
        for r in records:
            if r["workload"] == wname and r["m"] == 32:
                print(f"  {r['algo']:12s} ops/ch={r['ops_per_char']:6.3f} t={r['time_ms_median']:.3f}ms")


if __name__ == "__main__":
    main()
