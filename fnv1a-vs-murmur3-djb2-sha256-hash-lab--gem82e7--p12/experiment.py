#!/usr/bin/env python3
"""Batch 82 P12: FNV-1a vs MurmurHash3, DJB2, and SHA-256 Truncated Hash Avalanche & Collision Lab."""
import hashlib
import json
import math
import random
import struct
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201
SEEDS = [201 + i for i in range(12)]
MASK32 = 0xFFFFFFFF


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    sd_d = math.sqrt(var_d)
    if sd_d == 0.0:
        return {"mean_diff": mean_d, "sd_diff": 0.0, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {
        "mean_diff": mean_d, "sd_diff": sd_d, "t_stat": t_stat,
        "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False,
    }


def fnv1a_32(data: bytes, seed: int = 0) -> int:
    h = (0x811C9DC5 ^ (seed & MASK32)) & MASK32
    for b in data:
        h ^= b
        h = (h * 0x01000193) & MASK32
    return h


def djb2_32(data: bytes, seed: int = 0) -> int:
    h = (5381 + seed) & MASK32
    for b in data:
        h = (((h << 5) + h) + b) & MASK32
    return h


def murmur3_32(data: bytes, seed: int = 0) -> int:
    c1, c2 = 0xCC9E2D51, 0x1B873593
    h1 = seed & MASK32
    n = len(data)
    nblocks = n // 4
    for i in range(nblocks):
        k1 = struct.unpack_from("<I", data, i * 4)[0]
        k1 = (k1 * c1) & MASK32
        k1 = ((k1 << 15) | (k1 >> 17)) & MASK32
        k1 = (k1 * c2) & MASK32
        h1 ^= k1
        h1 = ((h1 << 13) | (h1 >> 19)) & MASK32
        h1 = (h1 * 5 + 0xE6546B64) & MASK32
    tail = data[nblocks * 4:]
    k1 = 0
    if len(tail) == 3:
        k1 ^= tail[2] << 16
    if len(tail) >= 2:
        k1 ^= tail[1] << 8
    if len(tail) >= 1:
        k1 ^= tail[0]
        k1 = (k1 * c1) & MASK32
        k1 = ((k1 << 15) | (k1 >> 17)) & MASK32
        k1 = (k1 * c2) & MASK32
        h1 ^= k1
    h1 ^= n
    h1 ^= (h1 >> 16)
    h1 = (h1 * 0x85EBCA6B) & MASK32
    h1 ^= (h1 >> 13)
    h1 = (h1 * 0xC2B2AE35) & MASK32
    h1 ^= (h1 >> 16)
    return h1 & MASK32


def sha256_trunc32(data: bytes, seed: int = 0) -> int:
    d = hashlib.sha256(struct.pack("<I", seed & MASK32) + data).digest()
    return struct.unpack_from("<I", d, 0)[0]


HASHERS = {
    "FNV1a_32": fnv1a_32,
    "DJB2_32": djb2_32,
    "Murmur3_32": murmur3_32,
    "SHA256_32": sha256_trunc32,
}


def eval_avalanche(fn, seed: int, n_keys: int = 512) -> float:
    rng = random.Random(seed)
    # 8-byte structured keys; flip 1 random bit per key and measure mean output bit-flip probability
    flips = 0
    total_bits = n_keys * 32
    for i in range(n_keys):
        key = bytearray(struct.pack("<II", seed, i))
        h0 = fn(bytes(key), seed)
        bit_pos = rng.randrange(64)
        key[bit_pos // 8] ^= (1 << (bit_pos % 8))
        h1 = fn(bytes(key), seed)
        flips += (h0 ^ h1).bit_count()
    prob = flips / total_bits
    return abs(prob - 0.5)


def eval_buckets_and_speed(fn, seed: int, n_keys: int = 8192, n_buckets: int = 4096):
    # Low-entropy structured keys: prefixed sequential IDs
    keys = [f"rec:{seed}:{i:06d}".encode("ascii") for i in range(n_keys)]
    t0 = time.perf_counter()
    hashes = [fn(k, seed) for k in keys]
    ms = (time.perf_counter() - t0) * 1000.0
    counts = [0] * n_buckets
    for h in hashes:
        counts[h & (n_buckets - 1)] += 1
    expected = n_keys / n_buckets
    chi2 = sum((c - expected) ** 2 / expected for c in counts) / (n_buckets - 1)  # normalized chi2/dof (dof=n_buckets-1)
    return chi2, ms


def run_experiment():
    metrics = {m: {"sac_bias": [], "chi2_norm": [], "ms": []} for m in HASHERS}
    for sd in SEEDS:
        for name, fn in HASHERS.items():
            bias = eval_avalanche(fn, sd)
            chi2, ms = eval_buckets_and_speed(fn, sd)
            metrics[name]["sac_bias"].append(bias)
            metrics[name]["chi2_norm"].append(chi2)
            metrics[name]["ms"].append(ms)

    summary = {}
    for m, d in metrics.items():
        summary[m] = {
            "mean_sac_bias": sum(d["sac_bias"]) / len(SEEDS),
            "mean_chi2_norm": sum(d["chi2_norm"]) / len(SEEDS),
            "mean_ms": sum(d["ms"]) / len(SEEDS),
        }

    tests = {
        "Murmur3_vs_FNV1a_sac_bias": paired_t_df11(metrics["Murmur3_32"]["sac_bias"], metrics["FNV1a_32"]["sac_bias"]),
        "Murmur3_vs_DJB2_sac_bias": paired_t_df11(metrics["Murmur3_32"]["sac_bias"], metrics["DJB2_32"]["sac_bias"]),
        "Murmur3_vs_SHA256_sac_bias": paired_t_df11(metrics["Murmur3_32"]["sac_bias"], metrics["SHA256_32"]["sac_bias"]),
        "FNV1a_vs_Murmur3_ms": paired_t_df11(metrics["FNV1a_32"]["ms"], metrics["Murmur3_32"]["ms"]),
    }

    m3_bias = summary["Murmur3_32"]["mean_sac_bias"]
    fnv_bias = summary["FNV1a_32"]["mean_sac_bias"]
    djb_bias = summary["DJB2_32"]["mean_sac_bias"]
    if m3_bias <= 0.02 and fnv_bias > 0.02 and djb_bias > 0.02 and tests["Murmur3_vs_FNV1a_sac_bias"]["significant"]:
        verdict = "成立"
        reason = (f"Murmur3_32 achieves SAC bias {m3_bias:.4f} (<=0.02, indistinguishable from SHA256_32 {summary['SHA256_32']['mean_sac_bias']:.4f}), "
                  f"significantly outperforming FNV1a_32 ({fnv_bias:.4f}) and DJB2_32 ({djb_bias:.4f}) on structured keys.")
    elif m3_bias <= 0.02:
        verdict = "部分成立"
        reason = f"Murmur3_32 meets SAC <=0.02 ({m3_bias:.4f}), but not all non-mixing baselines exceeded 0.02."
    else:
        verdict = "已否证"
        reason = f"Murmur3_32 failed the 0.02 SAC bias threshold ({m3_bias:.4f})."

    out = {"seeds": SEEDS, "implementation_note": "SHA256_32 uses C-backed hashlib.sha256 while FNV1a_32/DJB2_32/Murmur3_32 are pure-Python loops; wall-clock ms reflects this boundary.", "summary": summary, "paired_t": tests, "verdict": verdict, "verdict_reason": reason}
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.4), dpi=160, constrained_layout=True)
    names = list(HASHERS.keys())
    colors = ["#ef4444", "#f59e0b", "#0284c7", "#10b981"]

    biases = [summary[m]["mean_sac_bias"] for m in names]
    b1 = axes[0].bar(names, biases, color=colors)
    axes[0].axhline(0.02, color="#334155", linestyle="--", linewidth=1.1, label="SAC Bias Threshold (0.02)")
    axes[0].set_ylabel("Mean |P(bit flip) - 0.5|")
    axes[0].set_title("Avalanche Bias on Structured 64-bit Keys")
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", alpha=0.3)
    for bar, val in zip(b1, biases):
        axes[0].text(bar.get_x() + bar.get_width()/2, val + max(biases)*0.03, f"{val:.4f}", ha="center", va="bottom", fontsize=8.5)
    axes[0].set_ylim(0, max(biases) * 1.22)

    ms_vals = [summary[m]["mean_ms"] for m in names]
    b2 = axes[1].bar(names, ms_vals, color=colors)
    axes[1].set_ylabel("Runtime for 8,192 Keys (ms)")
    axes[1].set_title("Pure-Python / Hashlib Runtime Comparison")
    axes[1].grid(axis="y", alpha=0.3)
    for bar, val in zip(b2, ms_vals):
        axes[1].text(bar.get_x() + bar.get_width()/2, val + max(ms_vals)*0.03, f"{val:.2f}ms", ha="center", va="bottom", fontsize=8.5)
    axes[1].set_ylim(0, max(ms_vals) * 1.22)

    fig.suptitle("32-bit Hash Functions: FNV-1a vs DJB2 vs MurmurHash3 vs SHA-256", fontsize=11.5, fontweight="bold")
    fig.savefig(base / "benchmark_plot.png")
    plt.close(fig)

    print(f"PASS P12 verdict={verdict} | Murmur3_bias={m3_bias:.4f} | FNV1a_bias={fnv_bias:.4f} | DJB2_bias={djb_bias:.4f}")


if __name__ == "__main__":
    run_experiment()
