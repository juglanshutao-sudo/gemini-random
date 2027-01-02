#!/usr/bin/env python3
"""
Exploratory R&D Experiment (Batch 108, P15 — V3):
Consistent Hashing with Bounded Loads (CH-BL, c=1.25) vs Hash Ring (100 vnodes),
Rendezvous (HRW), and Jump Consistent Hash under Skewed Zipf Traffic & Node Churn (12 seeds).
"""

from __future__ import annotations

import bisect
import hashlib
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(10801, 10813))
N_SERVERS = 32
N_KEYS = 8000
N_REQUESTS = 40000
VNODES = 100
BOUNDED_C = 1.25
T_CRIT_DF11 = 2.201


def h64(s: str) -> int:
    return int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest(), "big")


def jump_hash(key: int, num_buckets: int) -> int:
    b = -1
    j = 0
    while j < num_buckets:
        b = j
        key = ((key * 2862933555777941757) + 1) & 0xFFFFFFFFFFFFFFFF
        j = int((b + 1) * (float(1 << 31) / float((key >> 33) + 1)))
    return b


def build_ring(server_ids: list[int], salt: str, vnodes: int = VNODES) -> tuple[list[int], list[int]]:
    pairs = []
    for s in server_ids:
        for v in range(vnodes):
            pairs.append((h64(f"{salt}:srv{s}:v{v}"), s))
    pairs.sort()
    return [p[0] for p in pairs], [p[1] for p in pairs]


def assign_ring(key_hashes: list[int], ring_pos: list[int], ring_srv: list[int]) -> list[int]:
    n = len(ring_pos)
    out = []
    for kh in key_hashes:
        idx = bisect.bisect_left(ring_pos, kh)
        if idx == n:
            idx = 0
        out.append(ring_srv[idx])
    return out


def assign_hrw(keys: list[str], server_ids: list[int], salt: str) -> list[int]:
    s_salts = [h64(f"{salt}:hrw:{s}") for s in server_ids]
    out = []
    for k in keys:
        kh = h64(f"{salt}:k:{k}")
        best_score = -1
        best_srv = server_ids[0]
        for s, ss in zip(server_ids, s_salts):
            x = (kh ^ ss) * 0xBF58476D1CE4E5B9 & 0xFFFFFFFFFFFFFFFF
            x = (x ^ (x >> 30)) * 0x94D049BB133111EB & 0xFFFFFFFFFFFFFFFF
            score = x ^ (x >> 31)
            if score > best_score:
                best_score = score
                best_srv = s
        out.append(best_srv)
    return out


def assign_jump(key_hashes: list[int], num_buckets: int) -> list[int]:
    return [jump_hash(kh, num_buckets) for kh in key_hashes]


def route_ch_bl(
    req_key_hashes: np.ndarray,
    ring_pos: list[int],
    ring_srv: list[int],
    server_ids: list[int],
    cap_factor: float = BOUNDED_C,
) -> tuple[dict[int, int], list[int]]:
    """Consistent Hashing with Bounded Loads (Mirrokni et al. 2018) over request stream."""
    assert cap_factor >= 1.0, f"cap_factor must be >= 1.0, got {cap_factor}"
    total_reqs = len(req_key_hashes)
    cap = math.ceil(cap_factor * (total_reqs / len(server_ids)))
    loads = {s: 0 for s in server_ids}
    n_ring = len(ring_pos)
    assignments = []
    for kh in req_key_hashes:
        idx = bisect.bisect_left(ring_pos, int(kh))
        if idx == n_ring:
            idx = 0
        steps = 0
        while loads[ring_srv[idx]] >= cap:
            idx += 1
            if idx == n_ring:
                idx = 0
            steps += 1
            if steps >= n_ring:
                raise RuntimeError("All servers reached capacity cap")
        srv = ring_srv[idx]
        loads[srv] += 1
        assignments.append(srv)
    return loads, assignments


def paired_t_test(a: list[float], b: list[float]) -> dict[str, float | bool]:
    diffs = np.array(a, dtype=np.float64) - np.array(b, dtype=np.float64)
    n = len(diffs)
    mean_d = float(np.mean(diffs))
    sd_d = float(np.std(diffs, ddof=1))
    if sd_d == 0.0:
        t_stat = 0.0 if mean_d == 0.0 else math.copysign(1e6, mean_d)
        sig = mean_d != 0.0
    else:
        se = sd_d / math.sqrt(n)
        t_stat = mean_d / se
        sig = abs(t_stat) > T_CRIT_DF11
    return {
        "mean_diff": mean_d,
        "sd_diff": sd_d,
        "t_stat": t_stat,
        "df": n - 1,
        "t_crit": T_CRIT_DF11,
        "significant": sig,
    }


def run() -> None:
    out_dir = Path(__file__).resolve().parent
    methods = ["CH-BL(1.25)", "Ring(100vn)", "Rendezvous", "JumpHash"]
    servers_all = list(range(N_SERVERS))
    servers_minus1 = list(range(N_SERVERS - 1))

    ranks = np.arange(1, N_KEYS + 1, dtype=np.float64)
    zipf_p = 1.0 / (ranks ** 1.1)
    zipf_p /= zipf_p.sum()

    max_ratio_zipf = {m: [] for m in methods}
    cv_zipf = {m: [] for m in methods}
    churn_move = {m: [] for m in methods}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        salt = f"seed{seed}"
        keys = [f"k_{seed}_{i}" for i in range(N_KEYS)]
        key_hashes = [h64(f"{salt}:key:{k}") for k in keys]

        req_idx = rng.choice(N_KEYS, size=N_REQUESTS, p=zipf_p)
        req_hashes = np.array([key_hashes[i] for i in req_idx], dtype=np.uint64)

        ring_pos, ring_srv = build_ring(servers_all, salt)
        ring_pos_m1, ring_srv_m1 = build_ring(servers_minus1, salt)

        loads_chbl, req_srv_chbl = route_ch_bl(req_hashes, ring_pos, ring_srv, servers_all)
        _, req_srv_chbl_m1 = route_ch_bl(req_hashes, ring_pos_m1, ring_srv_m1, servers_minus1)
        move_chbl = sum(a != b for a, b in zip(req_srv_chbl, req_srv_chbl_m1)) / N_REQUESTS

        map_ring = assign_ring(key_hashes, ring_pos, ring_srv)
        map_ring_m1 = assign_ring(key_hashes, ring_pos_m1, ring_srv_m1)
        loads_ring = {s: 0 for s in servers_all}
        for i in req_idx:
            loads_ring[map_ring[i]] += 1
        move_ring = sum(map_ring[i] != map_ring_m1[i] for i in req_idx) / N_REQUESTS

        map_hrw = assign_hrw(keys, servers_all, salt)
        map_hrw_m1 = assign_hrw(keys, servers_minus1, salt)
        loads_hrw = {s: 0 for s in servers_all}
        for i in req_idx:
            loads_hrw[map_hrw[i]] += 1
        move_hrw = sum(map_hrw[i] != map_hrw_m1[i] for i in req_idx) / N_REQUESTS

        map_jump = assign_jump(key_hashes, N_SERVERS)
        map_jump_m1 = assign_jump(key_hashes, N_SERVERS - 1)
        loads_jump = {s: 0 for s in servers_all}
        for i in req_idx:
            loads_jump[map_jump[i]] += 1
        move_jump = sum(map_jump[i] != map_jump_m1[i] for i in req_idx) / N_REQUESTS

        mean_load = N_REQUESTS / N_SERVERS
        for name, ldict, mv in [
            ("CH-BL(1.25)", loads_chbl, move_chbl),
            ("Ring(100vn)", loads_ring, move_ring),
            ("Rendezvous", loads_hrw, move_hrw),
            ("JumpHash", loads_jump, move_jump),
        ]:
            vals = np.array(list(ldict.values()), dtype=np.float64)
            max_ratio_zipf[name].append(float(np.max(vals) / mean_load))
            cv_zipf[name].append(float(np.std(vals, ddof=1) / mean_load))
            churn_move[name].append(float(mv * 100.0))

    t_max_vs_ring = paired_t_test(max_ratio_zipf["CH-BL(1.25)"], max_ratio_zipf["Ring(100vn)"])
    t_max_vs_hrw = paired_t_test(max_ratio_zipf["CH-BL(1.25)"], max_ratio_zipf["Rendezvous"])
    t_max_vs_jump = paired_t_test(max_ratio_zipf["CH-BL(1.25)"], max_ratio_zipf["JumpHash"])
    t_churn_vs_hrw = paired_t_test(churn_move["CH-BL(1.25)"], churn_move["Rendezvous"])

    bounded_ok = all(r <= BOUNDED_C + 0.005 for r in max_ratio_zipf["CH-BL(1.25)"])
    beats_all_peak = (
        t_max_vs_ring["significant"] and t_max_vs_ring["mean_diff"] < 0
        and t_max_vs_hrw["significant"] and t_max_vs_hrw["mean_diff"] < 0
        and t_max_vs_jump["significant"] and t_max_vs_jump["mean_diff"] < 0
    )
    higher_churn = t_churn_vs_hrw["significant"] and t_churn_vs_hrw["mean_diff"] > 0
    if not bounded_ok:
        verdict = "已否证"
    elif beats_all_peak:
        verdict = "有条件成立" if higher_churn else "成立"
    else:
        verdict = "部分成立"

    summary = {
        m: {
            "max_load_ratio_mean": float(np.mean(max_ratio_zipf[m])),
            "max_load_ratio_std": float(np.std(max_ratio_zipf[m], ddof=1)),
            "load_cv_mean": float(np.mean(cv_zipf[m])),
            "load_cv_std": float(np.std(cv_zipf[m], ddof=1)),
            "churn_move_pct_mean": float(np.mean(churn_move[m])),
            "churn_move_pct_std": float(np.std(churn_move[m], ddof=1)),
        }
        for m in methods
    }

    payload = {
        "experiment": "ch-bl-bounded-load-vs-ring-rendezvous-jump-hash-lab",
        "seeds": SEEDS,
        "n_servers": N_SERVERS,
        "n_keys": N_KEYS,
        "n_requests": N_REQUESTS,
        "zipf_alpha": 1.1,
        "bounded_c": BOUNDED_C,
        "verdict": verdict,
        "tradeoff_notes": (
            "CH-BL routes requests per-request once a server hits capacity cap c=1.25, which splits ultra-hot keys "
            "across spillover servers (trading cache affinity and higher churn displacement for strict peak-load capping). "
            "JumpHash churn measures removal of the highest-indexed bucket (N-1), as JumpHash does not support arbitrary node removal."
        ),
        "tests": {
            "max_load_chbl_vs_ring": t_max_vs_ring,
            "max_load_chbl_vs_hrw": t_max_vs_hrw,
            "max_load_chbl_vs_jump": t_max_vs_jump,
            "churn_pct_chbl_vs_hrw": t_churn_vs_hrw,
        },
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3-panel plot with non-negative clipped error bars
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=140)
    colors = {"CH-BL(1.25)": "#0284c7", "Ring(100vn)": "#16a34a", "Rendezvous": "#f59e0b", "JumpHash": "#dc2626"}

    ax = axes[0]
    m0 = np.array([summary[m]["max_load_ratio_mean"] for m in methods])
    s0 = np.array([summary[m]["max_load_ratio_std"] for m in methods])
    ax.bar(methods, m0, yerr=[np.minimum(m0, s0), s0], capsize=4, color=[colors[m] for m in methods], alpha=0.88)
    ax.axhline(BOUNDED_C, color="#0f172a", linestyle="--", linewidth=1.4, label=f"Cap c={BOUNDED_C}")
    ax.set_ylabel("Max Server Load / Mean Load")
    ax.set_title("Peak Load Imbalance (Zipf alpha=1.1)")
    ax.legend(fontsize=8)
    ax.grid(True, axis="y", alpha=0.3)

    ax = axes[1]
    m1 = np.array([summary[m]["load_cv_mean"] for m in methods])
    s1 = np.array([summary[m]["load_cv_std"] for m in methods])
    ax.bar(methods, m1, yerr=[np.minimum(m1, s1), s1], capsize=4, color=[colors[m] for m in methods], alpha=0.88)
    ax.set_ylabel("Load Coefficient of Variation (CV)")
    ax.set_title("Cluster Load Dispersion (CV)")
    ax.grid(True, axis="y", alpha=0.3)

    ax = axes[2]
    m2 = np.array([summary[m]["churn_move_pct_mean"] for m in methods])
    s2 = np.array([summary[m]["churn_move_pct_std"] for m in methods])
    ax.bar(methods, m2, yerr=[np.minimum(m2, s2), s2], capsize=4, color=[colors[m] for m in methods], alpha=0.88)
    ax.axhline(100.0 / N_SERVERS, color="#0f172a", linestyle="--", linewidth=1.4, label=f"Ideal 1/N ({100.0/N_SERVERS:.2f}%)")
    ax.set_ylabel("Traffic Relocated on 1-Node Removal (%)")
    ax.set_title("Churn Displacement Trade-off")
    ax.legend(fontsize=8)
    ax.grid(True, axis="y", alpha=0.3)

    fig.suptitle(f"Consistent Hashing with Bounded Loads (M={N_SERVERS}, Zipf=1.1, 12 seeds)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)

    print(f"P15_DONE verdict={verdict}")
    for m in methods:
        s = summary[m]
        print(f"  {m:12s} max/mean={s['max_load_ratio_mean']:.3f}, cv={s['load_cv_mean']:.3f}±{s['load_cv_std']:.3f}, churn={s['churn_move_pct_mean']:.2f}%")
    print(f"  t_max(CH-BL vs HRW)={t_max_vs_hrw['t_stat']:.2f}, t_churn(CH-BL vs HRW)={t_churn_vs_hrw['t_stat']:.2f}")


if __name__ == "__main__":
    run()
