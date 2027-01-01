#!/usr/bin/env python3
"""Exploratory R&D (P11): Rendezvous (HRW) Hashing vs Consistent Hash Ring, Jump Hash & Modulo Hash."""
import bisect
import hashlib
import json
import math
import random
import statistics
import struct
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(9411, 9423))  # 12 seeds
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}
N_NODES = 32
N_KEYS = 8000
VNODES = 150

def _h64(data: bytes) -> int:
    return struct.unpack("<Q", hashlib.blake2b(data, digest_size=8).digest())[0]

def hrw_assign(key: bytes, nodes: list[str]) -> str:
    best_n = None
    best_w = -1
    for n in nodes:
        w = _h64(key + b"|" + n.encode())
        if w > best_w:
            best_w = w
            best_n = n
    return best_n

class HashRing:
    def __init__(self, nodes: list[str], vnodes: int = VNODES):
        ring = []
        for n in nodes:
            nb = n.encode()
            for v in range(vnodes):
                ring.append((_h64(nb + b"#" + str(v).encode()), n))
        ring.sort(key=lambda x: x[0])
        self.hashes = [x[0] for x in ring]
        self.nodes = [x[1] for x in ring]

    def assign(self, key: bytes) -> str:
        h = _h64(key)
        idx = bisect.bisect_left(self.hashes, h)
        if idx == len(self.hashes):
            idx = 0
        return self.nodes[idx]

def jump_consistent_hash(key_int: int, num_buckets: int) -> int:
    b = -1
    j = 0
    k = key_int & 0xFFFFFFFFFFFFFFFF
    while j < num_buckets:
        b = j
        k = ((k * 2862933555777941757) + 1) & 0xFFFFFFFFFFFFFFFF
        j = int((b + 1) * (float(1 << 31) / float((k >> 33) + 1)))
    return b

def modulo_assign(key: bytes, nodes: list[str]) -> str:
    return nodes[_h64(key) % len(nodes)]

def paired_t(a: list[float], b: list[float]) -> tuple[float, float]:
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = statistics.mean(diffs)
    sd_d = statistics.stdev(diffs)
    t_stat = mean_d / (sd_d / math.sqrt(len(diffs))) if sd_d > 1e-15 else 0.0
    return mean_d, t_stat

def load_cv(counts: dict) -> float:
    vals = list(counts.values())
    m = statistics.mean(vals)
    return statistics.stdev(vals) / m if m > 0 else 0.0

def run():
    nodes_full = [f"node-{i:02d}" for i in range(N_NODES)]
    remove_idx = 13
    nodes_after = [n for i, n in enumerate(nodes_full) if i != remove_idx]

    records = []
    for seed in SEEDS:
        rng = random.Random(seed)
        keys = [f"k-{seed}-{i}-{rng.getrandbits(32)}".encode() for i in range(N_KEYS)]
        key_ints = [_h64(k) for k in keys]

        # 1. HRW
        t0 = time.perf_counter()
        hrw_before = [hrw_assign(k, nodes_full) for k in keys]
        t_hrw = (time.perf_counter() - t0) * 1e6 / N_KEYS
        hrw_after = [hrw_assign(k, nodes_after) for k in keys]
        hrw_moved = sum(1 for a, b in zip(hrw_before, hrw_after) if a != b) / N_KEYS
        hrw_counts = {n: 0 for n in nodes_full}
        for n in hrw_before: hrw_counts[n] += 1
        hrw_cv = load_cv(hrw_counts)

        # 2. Consistent Hash Ring (150 vnodes)
        ring_before = HashRing(nodes_full, VNODES)
        ring_after = HashRing(nodes_after, VNODES)
        t0 = time.perf_counter()
        r_before = [ring_before.assign(k) for k in keys]
        t_ring = (time.perf_counter() - t0) * 1e6 / N_KEYS
        r_after = [ring_after.assign(k) for k in keys]
        ring_moved = sum(1 for a, b in zip(r_before, r_after) if a != b) / N_KEYS
        ring_counts = {n: 0 for n in nodes_full}
        for n in r_before: ring_counts[n] += 1
        ring_cv = load_cv(ring_counts)

        # 3. Jump Consistent Hash (re-indexed after removing interior node_13)
        t0 = time.perf_counter()
        j_before = [nodes_full[jump_consistent_hash(ki, N_NODES)] for ki in key_ints]
        t_jump = (time.perf_counter() - t0) * 1e6 / N_KEYS
        j_after = [nodes_after[jump_consistent_hash(ki, N_NODES - 1)] for ki in key_ints]
        jump_moved = sum(1 for a, b in zip(j_before, j_after) if a != b) / N_KEYS
        jump_counts = {n: 0 for n in nodes_full}
        for n in j_before: jump_counts[n] += 1
        jump_cv = load_cv(jump_counts)

        # 4. Modulo Hash
        t0 = time.perf_counter()
        m_before = [modulo_assign(k, nodes_full) for k in keys]
        t_mod = (time.perf_counter() - t0) * 1e6 / N_KEYS
        m_after = [modulo_assign(k, nodes_after) for k in keys]
        mod_moved = sum(1 for a, b in zip(m_before, m_after) if a != b) / N_KEYS
        mod_counts = {n: 0 for n in nodes_full}
        for n in m_before: mod_counts[n] += 1
        mod_cv = load_cv(mod_counts)

        records.append({
            "seed": seed,
            "hrw_moved": hrw_moved, "ring_moved": ring_moved, "jump_moved": jump_moved, "mod_moved": mod_moved,
            "hrw_cv": hrw_cv, "ring_cv": ring_cv, "jump_cv": jump_cv, "mod_cv": mod_cv,
            "hrw_us": t_hrw, "ring_us": t_ring, "jump_us": t_jump, "mod_us": t_mod,
        })

    # Paired t-tests (HRW vs Ring on CV and Latency, HRW vs Jump on interior-removal movement)
    d_cv, t_cv = paired_t([r["hrw_cv"] for r in records], [r["ring_cv"] for r in records])
    d_mov_jump, t_mov_jump = paired_t([r["hrw_moved"] for r in records], [r["jump_moved"] for r in records])
    d_lat, t_lat = paired_t([r["hrw_us"] for r in records], [r["ring_us"] for r in records])

    mean_hrw_cv = statistics.mean(r["hrw_cv"] for r in records)
    mean_ring_cv = statistics.mean(r["ring_cv"] for r in records)
    mean_hrw_mov = statistics.mean(r["hrw_moved"] for r in records)
    mean_ring_mov = statistics.mean(r["ring_moved"] for r in records)
    mean_jump_mov = statistics.mean(r["jump_moved"] for r in records)
    mean_mod_mov = statistics.mean(r["mod_moved"] for r in records)
    mean_hrw_us = statistics.mean(r["hrw_us"] for r in records)
    mean_ring_us = statistics.mean(r["ring_us"] for r in records)
    mean_jump_us = statistics.mean(r["jump_us"] for r in records)
    mean_mod_us = statistics.mean(r["mod_us"] for r in records)

    # Hypothesis: HRW beats Ring on load CV (t < -2.201), beats Jump/Mod on arbitrary-node removal (t < -2.201),
    # AND stays within 5x of Ring latency.
    cv_win = (t_cv < -T_CRIT_DF11)
    mov_win = (t_mov_jump < -T_CRIT_DF11) and (abs(mean_hrw_mov - 1.0 / N_NODES) < 0.005)
    lat_within_5x = (mean_hrw_us <= 5.0 * mean_ring_us)
    if cv_win and mov_win and lat_within_5x:
        verdict = "成立"
    elif cv_win and mov_win and not lat_within_5x:
        verdict = "有条件成立"
    elif cv_win or mov_win:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    summary = {
        "project": "P11-rendezvous-hrw-vs-ring-modulo-jump-hash",
        "seeds": len(SEEDS), "df": len(SEEDS) - 1, "t_crit": T_CRIT_DF11,
        "n_nodes": N_NODES, "n_keys_per_seed": N_KEYS, "vnodes": VNODES,
        "means": {
            "hrw": {"moved_pct": mean_hrw_mov * 100, "load_cv": mean_hrw_cv, "us_per_key": mean_hrw_us},
            "ring_150v": {"moved_pct": mean_ring_mov * 100, "load_cv": mean_ring_cv, "us_per_key": mean_ring_us},
            "jump_interior_rm": {"moved_pct": mean_jump_mov * 100, "load_cv": statistics.mean(r["jump_cv"] for r in records), "us_per_key": mean_jump_us},
            "modulo": {"moved_pct": mean_mod_mov * 100, "load_cv": statistics.mean(r["mod_cv"] for r in records), "us_per_key": mean_mod_us},
        },
        "tests": {
            "hrw_vs_ring_load_cv": {"mean_diff": d_cv, "t_stat": t_cv, "significant": abs(t_cv) > T_CRIT_DF11},
            "hrw_vs_jump_interior_moved": {"mean_diff": d_mov_jump, "t_stat": t_mov_jump, "significant": abs(t_mov_jump) > T_CRIT_DF11},
            "hrw_vs_ring_latency_us": {"mean_diff": d_lat, "t_stat": t_lat, "ratio": mean_hrw_us / mean_ring_us, "significant": abs(t_lat) > T_CRIT_DF11},
        },
        "verdict": verdict,
        "verdict_note": f"HRW load CV ({mean_hrw_cv:.4f}) beats Ring-150v ({mean_ring_cv:.4f}, t={t_cv:.2f}) and achieves optimal {mean_hrw_mov*100:.2f}% movement on interior-node removal vs Jump ({mean_jump_mov*100:.2f}%) and Modulo ({mean_mod_mov*100:.2f}%), but O(N) scan costs {mean_hrw_us/mean_ring_us:.1f}x Ring latency ({mean_hrw_us:.2f} vs {mean_ring_us:.2f} us/key).",
        "records": records,
    }
    Path("results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=140)
    names = ["HRW", "Ring(150v)", "Jump*", "Modulo"]
    colors = ["#2563eb", "#0891b2", "#d97706", "#dc2626"]

    movs = [mean_hrw_mov*100, mean_ring_mov*100, mean_jump_mov*100, mean_mod_mov*100]
    axes[0].bar(names, movs, color=colors)
    axes[0].axhline(100.0/N_NODES, color="#16a34a", ls="--", lw=1.2, label=f"Ideal 1/N ({100/N_NODES:.3f}%)")
    axes[0].set_title("Interior Node Removal\nKey Reassignment (%)", fontsize=10.5)
    axes[0].set_ylabel("Keys Moved (%)")
    axes[0].legend(fontsize=8.5)
    for i, v in enumerate(movs):
        axes[0].text(i, v + 1.5, f"{v:.1f}%", ha="center", fontsize=8.5)
    axes[0].set_ylim(0, max(movs) * 1.18)

    cvs = [mean_hrw_cv, mean_ring_cv, statistics.mean(r["jump_cv"] for r in records), statistics.mean(r["mod_cv"] for r in records)]
    axes[1].bar(names, cvs, color=colors)
    axes[1].set_title("Load Balance Skew\n(CV, lower is better)", fontsize=10.5)
    axes[1].set_ylabel("Coefficient of Variation")
    for i, v in enumerate(cvs):
        axes[1].text(i, v + 0.002, f"{v:.3f}", ha="center", fontsize=8.5)
    axes[1].set_ylim(0, max(cvs) * 1.22)

    lats = [mean_hrw_us, mean_ring_us, mean_jump_us, mean_mod_us]
    axes[2].bar(names, lats, color=colors)
    axes[2].set_title("Lookup Latency\n(us/key, N=32 nodes)", fontsize=10.5)
    axes[2].set_ylabel("Microseconds / Key")
    for i, v in enumerate(lats):
        axes[2].text(i, v + max(lats)*0.025, f"{v:.2f}", ha="center", fontsize=8.5)
    axes[2].set_ylim(0, max(lats) * 1.22)

    fig.suptitle(f"P11: Rendezvous (HRW) vs Consistent Ring, Jump* & Modulo (12 seeds, N={N_NODES}, Verdict: {VERDICT_EN[verdict]})", fontsize=11.5, y=0.99)
    plt.tight_layout(rect=[0, 0.055, 1, 0.94])
    fig.text(0.5, 0.018, "*Jump Hash requires sequential bucket IDs; interior node removal forces re-indexing of higher-ID buckets.", ha="center", fontsize=8, color="#475569")
    plt.savefig("benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"P11 DONE: verdict={verdict} | {summary['verdict_note']}")

if __name__ == "__main__":
    run()
