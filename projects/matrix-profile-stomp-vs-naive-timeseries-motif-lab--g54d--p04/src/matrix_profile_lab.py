"""Matrix Profile Lab: STOMP O(n^2) Incremental Dot-Product vs Naive O(n^2 m) Motif/Discord Discovery."""
from __future__ import annotations
import json
import os
import math
import time
from typing import Tuple
import numpy as np


def _sliding_mean_std(ts: np.ndarray, m: int) -> Tuple[np.ndarray, np.ndarray]:
    cs = np.concatenate(([0.0], np.cumsum(ts)))
    cs2 = np.concatenate(([0.0], np.cumsum(ts * ts)))
    means = (cs[m:] - cs[:-m]) / m
    var = np.maximum((cs2[m:] - cs2[:-m]) / m - means * means, 1e-12)
    return means, np.sqrt(var)


def matrix_profile_naive(ts: np.ndarray, m: int) -> Tuple[np.ndarray, np.ndarray]:
    """O(n^2 * m) reference z-normalized Euclidean Matrix Profile with exclusion zone m//2."""
    n = len(ts)
    k = n - m + 1
    excl = m // 2
    subs = np.array([ts[i:i + m] for i in range(k)], dtype=np.float64)
    means = subs.mean(axis=1, keepdims=True)
    stds = np.maximum(subs.std(axis=1, keepdims=True), 1e-6)
    zn = (subs - means) / stds
    mp = np.full(k, np.inf)
    pi = np.full(k, -1, dtype=np.int64)
    for i in range(k):
        diffs = zn - zn[i]
        dists = np.sqrt(np.sum(diffs * diffs, axis=1))
        lo, hi = max(0, i - excl), min(k, i + excl + 1)
        dists[lo:hi] = np.inf
        j = int(np.argmin(dists))
        mp[i] = dists[j]
        pi[i] = j
    return mp, pi


def matrix_profile_stomp(ts: np.ndarray, m: int) -> Tuple[np.ndarray, np.ndarray]:
    """STOMP O(n^2) incremental sliding dot-product update (Zhu et al., ICDM 2016)."""
    n = len(ts)
    k = n - m + 1
    excl = m // 2
    means, stds = _sliding_mean_std(ts, m)
    # Initial dot products QT[j] = dot(ts[0:m], ts[j:j+m])
    qt = np.correlate(ts, ts[:m], mode="valid").astype(np.float64)
    qt_first = qt.copy()
    mp = np.full(k, np.inf)
    pi = np.full(k, -1, dtype=np.int64)

    def _update_row(i: int, cur_qt: np.ndarray):
        denom = np.maximum(m * stds[i] * stds, 1e-12)
        corr = np.clip((cur_qt - m * means[i] * means) / denom, -1.0, 1.0)
        dists = np.sqrt(np.maximum(2.0 * m * (1.0 - corr), 0.0))
        lo, hi = max(0, i - excl), min(k, i + excl + 1)
        dists[lo:hi] = np.inf
        j = int(np.argmin(dists))
        mp[i] = dists[j]
        pi[i] = j

    _update_row(0, qt)
    for i in range(1, k):
        # O(n) incremental update from row i-1 to row i
        qt_next = np.empty_like(qt)
        qt_next[0] = qt_first[i]
        qt_next[1:] = qt[:-1] - ts[i - 1] * ts[:k - 1] + ts[i + m - 1] * ts[m:m + k - 1]
        qt = qt_next
        _update_row(i, qt)
    return mp, pi


def generate_synthetic_ecg_with_motif_and_discord(n: int, m: int, seed: int = 42) -> Tuple[np.ndarray, int, int, int]:
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 12 * np.pi, n)
    ts = np.sin(t) + 0.35 * np.sin(3 * t) + rng.normal(0, 0.12, size=n)
    # Plant twin motif
    motif = np.sin(np.linspace(0, 4 * np.pi, m)) * np.hanning(m) * 2.2
    m1, m2 = n // 6, (2 * n) // 3
    ts[m1:m1 + m] = motif + rng.normal(0, 0.02, size=m)
    ts[m2:m2 + m] = motif + rng.normal(0, 0.02, size=m)
    # Plant discord (anomalous high-frequency chirp burst)
    disc = (4 * n) // 9
    ts[disc:disc + m] = rng.normal(0, 2.2, size=m) + np.linspace(-2.5, 2.5, m) * np.where(np.arange(m) % 3 == 0, 1.5, -1.0)
    return ts, m1, m2, disc


def run_benchmark(out_dir: str) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    m = 32
    lengths = [256, 512, 1024, 1536]
    rows = []
    for n in lengths:
        ts, m1, m2, disc = generate_synthetic_ecg_with_motif_and_discord(n, m, seed=100 + n)
        t0 = time.perf_counter()
        mp_naive, _ = matrix_profile_naive(ts, m)
        naive_ms = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        mp_stomp, pi_stomp = matrix_profile_stomp(ts, m)
        stomp_ms = (time.perf_counter() - t0) * 1000.0

        max_abs_err = float(np.max(np.abs(mp_naive - mp_stomp)))
        found_motif = int(np.argmin(mp_stomp))
        found_discord = int(np.argmax(mp_stomp))
        rows.append({
            "n": n, "m": m,
            "naive_ms": round(naive_ms, 2),
            "stomp_ms": round(stomp_ms, 2),
            "speedup": round(naive_ms / max(stomp_ms, 1e-4), 2),
            "max_abs_diff": round(max_abs_err, 6),
            "motif_hit_err": min(abs(found_motif - m1), abs(found_motif - m2)),
            "discord_hit_err": abs(found_discord - disc),
        })

    # Plot on n=512
    ts, m1, m2, disc = generate_synthetic_ecg_with_motif_and_discord(512, m, seed=7)
    mp, _ = matrix_profile_stomp(ts, m)
    found_m = int(np.argmin(mp))
    found_d = int(np.argmax(mp))

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4), dpi=140)
    x = [r["n"] for r in rows]
    axes[0].plot(x, [r["naive_ms"] for r in rows], "o-", lw=2, label="Naive O(n^2 m)")
    axes[0].plot(x, [r["stomp_ms"] for r in rows], "s-", lw=2, label="STOMP O(n^2)")
    axes[0].set_title(f"Matrix Profile Scaling (subsequence m={m})")
    axes[0].set_xlabel("Time-series length n")
    axes[0].set_ylabel("Runtime (ms)")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    axes[1].plot(mp, lw=1.6, color="#0f766e", label="Matrix Profile P[i]")
    axes[1].axvline(found_m, color="#2563eb", ls="--", label=f"Top Motif @ {found_m}")
    axes[1].axvline(found_d, color="#dc2626", ls=":", lw=2, label=f"Top Discord @ {found_d}")
    axes[1].set_title("STOMP Matrix Profile (Motif Minimum vs Discord Peak)")
    axes[1].set_xlabel("Subsequence start index")
    axes[1].set_ylabel("z-Normalized Euclidean Distance")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "output.png"))
    plt.close(fig)

    summary = {"subsequence_m": m, "scaling": rows}
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(json.dumps(run_benchmark(out), indent=2))
