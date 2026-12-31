#!/usr/bin/env python3
"""
P13 Exploratory R&D: FastCDC (Gear Hash + Normalized Chunking) vs Rabin-Karp CDC & Fixed-Size Chunking
Batch: 20270101-gem-80c5 (gem80c5)

Falsifiable Hypothesis:
  H1 (Prefix Prepend Boundary Shift): When a 17-byte header is prepended to a 128 KB binary file,
      Fixed-Size 1 KB chunking suffers catastrophic boundary-shift collapse (~0% dedup savings),
      whereas FastCDC (Gear rolling hash, avg ~1 KB) and Rabin-Karp CDC preserve >90% dedup
      savings (paired t-test, 12 seeds, df=11, alpha=0.05, |t| > 2.201), with 100% lossless
      chunk reassembly.
  H2 (Scattered Byte Insertions): Under 24 random 1..16-byte insertions across 128 KB, FastCDC
      and Rabin-Karp CDC both achieve statistically significantly higher dedup savings than
      Fixed-Size chunking.
  H3 (In-Place Block Overwrites, No Shift): Under 6 localized 256-byte in-place overwrites (no
      byte shifts), Fixed-Size chunking matches or beats CDC due to zero chunk-boundary jitter.
"""
import hashlib
import json
import math
import os
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(8031, 8043))  # 12 reproducible seeds
FILE_SIZE = 131072  # 128 KB
TARGET_CHUNK = 1024
MIN_CHUNK = 256
MAX_CHUNK = 4096
T_CRIT_DF11 = 2.201

# Deterministic 256-entry 32-bit Gear hash table
_GEAR_RNG = random.Random(20270101)
GEAR_TABLE = [_GEAR_RNG.getrandbits(32) for _ in range(256)]


def chunk_fixed(data: bytes, size: int = TARGET_CHUNK):
    return [data[i:i + size] for i in range(0, len(data), size)]


def chunk_fastcdc(data: bytes, min_sz=MIN_CHUNK, avg_sz=TARGET_CHUNK, max_sz=MAX_CHUNK):
    """Xia et al. (USENIX ATC 2016) FastCDC with Gear hash and normalized chunking (NC level 1)."""
    mask_s = (1 << 11) - 1  # stricter mask before avg_sz (2x harder -> tighter size variance)
    mask_l = (1 << 9) - 1   # looser mask after avg_sz
    n = len(data)
    chunks = []
    pos = 0
    while pos < n:
        rem = n - pos
        if rem <= min_sz:
            chunks.append(data[pos:])
            break
        end_max = min(pos + max_sz, n)
        normal = min(pos + avg_sz, end_max)
        fp = 0
        i = pos + min_sz
        cut = end_max
        while i < normal:
            fp = ((fp << 1) + GEAR_TABLE[data[i]]) & 0xFFFFFFFF
            if (fp & mask_s) == 0:
                cut = i + 1
                break
            i += 1
        else:
            while i < end_max:
                fp = ((fp << 1) + GEAR_TABLE[data[i]]) & 0xFFFFFFFF
                if (fp & mask_l) == 0:
                    cut = i + 1
                    break
                i += 1
        chunks.append(data[pos:cut])
        pos = cut
    return chunks


def chunk_rabin_cdc(data: bytes, min_sz=MIN_CHUNK, max_sz=MAX_CHUNK, win=32):
    """Rabin-Karp polynomial rolling hash CDC (base=257, mod=2^32, 10-bit mask -> avg ~1 KB)."""
    mask = (1 << 10) - 1
    base = 257
    base_pow = pow(base, win - 1, 1 << 32)
    n = len(data)
    chunks = []
    pos = 0
    while pos < n:
        rem = n - pos
        if rem <= min_sz:
            chunks.append(data[pos:])
            break
        end_max = min(pos + max_sz, n)
        h = 0
        start_w = pos + min_sz - win
        for j in range(start_w, pos + min_sz):
            h = (h * base + data[j]) & 0xFFFFFFFF
        cut = end_max
        for i in range(pos + min_sz, end_max):
            out_b = data[i - win]
            in_b = data[i]
            h = ((h - out_b * base_pow) * base + in_b) & 0xFFFFFFFF
            if (h & mask) == 0:
                cut = i + 1
                break
        chunks.append(data[pos:cut])
        pos = cut
    return chunks


def chunk_fixed_4k(data: bytes):
    return chunk_fixed(data, 4096)


def dedup_savings_pct(v1: bytes, v2: bytes, chunk_fn) -> float:
    c1 = chunk_fn(v1)
    c2 = chunk_fn(v2)
    assert b"".join(c1) == v1 and b"".join(c2) == v2
    store = {hashlib.blake2b(ch, digest_size=16).digest() for ch in c1}
    reused_bytes = sum(len(ch) for ch in c2 if hashlib.blake2b(ch, digest_size=16).digest() in store)
    return (100.0 * reused_bytes / len(v2)) if len(v2) > 0 else 0.0


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    deterministic = var_d <= 1e-18
    se = math.sqrt(var_d / n) if not deterministic else 0.0
    t_stat = mean_d / se if se > 0 else (0.0 if abs(mean_d) <= 1e-18 else math.copysign(999.0, mean_d))
    return {
        "mean_diff": round(mean_d, 3),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "t_crit_005": T_CRIT_DF11,
        "sig_005": abs(t_stat) > T_CRIT_DF11,
        "deterministic": deterministic,
    }


def make_base(seed: int) -> bytes:
    rng = random.Random(seed)
    return rng.randbytes(FILE_SIZE)


def edit_prepend(v1: bytes, seed: int) -> bytes:
    rng = random.Random(seed + 100)
    return rng.randbytes(17) + v1


def edit_scattered_inserts(v1: bytes, seed: int) -> bytes:
    rng = random.Random(seed + 200)
    buf = bytearray(v1)
    for _ in range(24):
        pos = rng.randrange(0, len(buf))
        ins = rng.randbytes(rng.randint(1, 16))
        buf[pos:pos] = ins
    return bytes(buf)


def edit_inplace_overwrites(v1: bytes, seed: int) -> bytes:
    rng = random.Random(seed + 300)
    buf = bytearray(v1)
    for _ in range(6):
        pos = rng.randrange(0, len(buf) - 256)
        buf[pos:pos + 256] = rng.randbytes(256)
    return bytes(buf)


def run_regime(name, edit_fn):
    dedup = {m: [] for m in ["fastcdc", "rabin_cdc", "fixed_1k", "fixed_4k"]}
    fns = {
        "fastcdc": chunk_fastcdc,
        "rabin_cdc": chunk_rabin_cdc,
        "fixed_1k": chunk_fixed,
        "fixed_4k": chunk_fixed_4k,
    }
    for seed in SEEDS:
        v1 = make_base(seed)
        v2 = edit_fn(v1, seed)
        for m, fn in fns.items():
            dedup[m].append(dedup_savings_pct(v1, v2, fn))

    summary = {
        m: {"mean_dedup_pct": round(float(np.mean(v)), 2), "std_dedup_pct": round(float(np.std(v, ddof=1)), 2)}
        for m, v in dedup.items()
    }
    tests = {
        "fastcdc_vs_fixed1k": paired_t_df11(dedup["fastcdc"], dedup["fixed_1k"]),
        "rabin_vs_fixed1k": paired_t_df11(dedup["rabin_cdc"], dedup["fixed_1k"]),
        "fastcdc_vs_rabin": paired_t_df11(dedup["fastcdc"], dedup["rabin_cdc"]),
    }
    return {"regime": name, "summary": summary, "paired_t_tests": tests}


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    r1 = run_regime("prefix_prepend_17b", edit_prepend)
    r2 = run_regime("scattered_24_inserts", edit_scattered_inserts)
    r3 = run_regime("inplace_6x256b_overwrites", edit_inplace_overwrites)

    h1 = (
        r1["paired_t_tests"]["fastcdc_vs_fixed1k"]["sig_005"] and r1["paired_t_tests"]["fastcdc_vs_fixed1k"]["mean_diff"] > 0
        and r1["paired_t_tests"]["rabin_vs_fixed1k"]["sig_005"] and r1["paired_t_tests"]["rabin_vs_fixed1k"]["mean_diff"] > 0
    )
    h2 = (
        r2["paired_t_tests"]["fastcdc_vs_fixed1k"]["sig_005"] and r2["paired_t_tests"]["fastcdc_vs_fixed1k"]["mean_diff"] > 0
        and r2["paired_t_tests"]["rabin_vs_fixed1k"]["sig_005"] and r2["paired_t_tests"]["rabin_vs_fixed1k"]["mean_diff"] > 0
    )
    h3_fixed_competitive = r3["summary"]["fixed_1k"]["mean_dedup_pct"] >= r3["summary"]["fastcdc"]["mean_dedup_pct"] - 1.0
    verdict = "有条件成立" if (h1 and h2 and h3_fixed_competitive) else ("成立" if (h1 and h2) else "部分成立")

    results = {
        "project_id": "fastcdc-vs-rabin-fixed-chunking-dedup-lab--gem80c5--p13",
        "batch_id": "20270101-gem-80c5",
        "seeds": SEEDS,
        "params": {"file_size": FILE_SIZE, "target_chunk": TARGET_CHUNK, "min_chunk": MIN_CHUNK, "max_chunk": MAX_CHUNK},
        "verdict": verdict,
        "h1_prepend_cdc_wins": h1,
        "h2_inserts_cdc_wins": h2,
        "h3_inplace_fixed_competitive": h3_fixed_competitive,
        "regimes": [r1, r2, r3],
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=140)
    methods = ["fastcdc", "rabin_cdc", "fixed_1k", "fixed_4k"]
    labels = ["FastCDC\n(Gear ~1KB)", "Rabin CDC\n(Poly ~1KB)", "Fixed\n1 KB", "Fixed\n4 KB"]
    colors = ["#2563eb", "#059669", "#d97706", "#ef4444"]
    titles = [
        "Regime 1: 17-Byte Prefix Prepend\n(Boundary-Shift Collapse)",
        "Regime 2: 24 Scattered Inserts\n(Versioned Binary Edits)",
        "Regime 3: 6×256B In-Place Overwrite\n(Zero Byte Shift)",
    ]
    for ax, reg, title in zip(axes, [r1, r2, r3], titles):
        means = [reg["summary"][m]["mean_dedup_pct"] for m in methods]
        stds = [reg["summary"][m]["std_dedup_pct"] for m in methods]
        lo = [min(m, sd) for m, sd in zip(means, stds)]
        bars = ax.bar(labels, means, yerr=[lo, stds], capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Deduplication Reuse Ratio (%)", fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.set_ylim(0, 118)
        for bar, m_val, sd_val in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2.0, m_val + sd_val + 2.5,
                    f"{m_val:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")

    en_verdict = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    fig.suptitle(f"P13 Content-Defined vs Fixed Chunking Dedup (128 KB, 12 Seeds) — Verdict: {en_verdict}",
                 fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)

    print(f"P13 DONE | verdict={verdict} | h1={h1} h2={h2} h3={h3_fixed_competitive}")
    for reg in [r1, r2, r3]:
        s = reg["summary"]
        print(f"  {reg['regime']}: FastCDC={s['fastcdc']['mean_dedup_pct']}% Rabin={s['rabin_cdc']['mean_dedup_pct']}% "
              f"Fix1K={s['fixed_1k']['mean_dedup_pct']}% Fix4K={s['fixed_4k']['mean_dedup_pct']}% | "
              f"t(FC-F1K)={reg['paired_t_tests']['fastcdc_vs_fixed1k']['t_stat']}")


if __name__ == "__main__":
    main()
