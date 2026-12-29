#!/usr/bin/env python3
"""
P15 Exploratory R&D: Geo-Distributed Quorum Replication Tail-Latency & Availability Lab.

Refutable Hypotheses:
- H1 (Asymmetric Read-Optimized Quorum Gain): On a 5-region geo-distributed store (N=5) with log-normal
  cross-region RTT jitter (10 seeds, 5000 ops/seed), Read-Fast Asymmetric Quorum (W=4, R=2) cuts read p99
  latency by >= 40% vs Symmetric Majority (W=3, R=3) while keeping write p99 within <= 1.5x of Majority.
  Failure criterion: Read p99 reduction < 40% OR Write p99 exceeds 1.5x of Majority.
- H2 (Single-Region Outage Resilience): Under 1 failed remote region (4/5 alive), Strict All-Write (W=5, R=1)
  suffers 100% write unavailability, while Majority (W=3, R=3) maintains 100% availability with <= 25% read
  p99 inflation, whereas (W=4, R=2) survives but suffers >= 35% write p99 inflation due to needing all 4
  surviving nodes (zero straggler hedging).
  Failure criterion: Majority read p99 inflates > 25%, or (W=4, R=2) write p99 inflates < 35%.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# 5-region base one-way RTTs (ms) from client region 0 (e.g. US-East -> US-East, US-West, EU-West, Tokyo, Sydney)
BASE_RTT_MS = np.array([4.0, 62.0, 82.0, 155.0, 210.0])


def sample_rtts(rng: np.random.Generator, n_ops: int, alive_mask: np.ndarray):
    # Multiplicative log-normal jitter (median=1.0, heavy right tail sigma=0.35) + occasional GC/packet-loss spike
    jitter = rng.lognormal(mean=0.0, sigma=0.35, size=(n_ops, len(BASE_RTT_MS)))
    spikes = (rng.random((n_ops, len(BASE_RTT_MS))) < 0.015) * rng.uniform(40.0, 140.0, size=(n_ops, len(BASE_RTT_MS)))
    rtts = BASE_RTT_MS[None, :] * jitter + spikes
    rtts[:, ~alive_mask] = np.inf
    return rtts


def quorum_latency(rtts: np.ndarray, q: int):
    # k-th fastest response among all nodes (1-indexed)
    sorted_r = np.sort(rtts, axis=1)
    lat = sorted_r[:, q - 1]
    avail = float(np.mean(np.isfinite(lat)))
    finite = lat[np.isfinite(lat)]
    if len(finite) == 0:
        return {"avail": 0.0, "p50": None, "p99": None}
    return {
        "avail": round(avail, 4),
        "p50": round(float(np.percentile(finite, 50)), 2),
        "p99": round(float(np.percentile(finite, 99)), 2),
    }


def simulate_configs(seeds: int = 10, n_ops: int = 5000):
    configs = {
        "Majority_W3_R3": (3, 3),
        "Asym_W4_R2": (4, 2),
        "AllWrite_W5_R1": (5, 1),
        "WriteFast_W2_R4": (2, 4),
    }
    scenarios = {
        "healthy_5of5": np.array([True, True, True, True, True]),
        "outage_1_remote": np.array([True, True, True, False, True]),  # Tokyo region down
    }
    agg = {sc: {cfg: {"r_p50": [], "r_p99": [], "w_p50": [], "w_p99": [], "w_avail": []} for cfg in configs} for sc in scenarios}

    for s in range(seeds):
        rng = np.random.default_rng(400 + s)
        for sc_name, mask in scenarios.items():
            r_rtts = sample_rtts(rng, n_ops, mask)
            w_rtts = sample_rtts(rng, n_ops, mask)
            for cfg, (w, r) in configs.items():
                rm = quorum_latency(r_rtts, r)
                wm = quorum_latency(w_rtts, w)
                if rm["p99"] is not None:
                    agg[sc_name][cfg]["r_p50"].append(rm["p50"])
                    agg[sc_name][cfg]["r_p99"].append(rm["p99"])
                agg[sc_name][cfg]["w_avail"].append(wm["avail"])
                if wm["p99"] is not None:
                    agg[sc_name][cfg]["w_p50"].append(wm["p50"])
                    agg[sc_name][cfg]["w_p99"].append(wm["p99"])

    summary = {}
    for sc in scenarios:
        summary[sc] = {}
        for cfg in configs:
            d = agg[sc][cfg]
            summary[sc][cfg] = {
                "read_p50_ms": round(float(np.mean(d["r_p50"])), 2) if d["r_p50"] else None,
                "read_p99_ms": round(float(np.mean(d["r_p99"])), 2) if d["r_p99"] else None,
                "write_p50_ms": round(float(np.mean(d["w_p50"])), 2) if d["w_p50"] else None,
                "write_p99_ms": round(float(np.mean(d["w_p99"])), 2) if d["w_p99"] else None,
                "write_avail": round(float(np.mean(d["w_avail"])), 4),
            }
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=10)
    args = ap.parse_args()

    out_dir = Path(__file__).resolve().parent
    if args.self_test:
        s = simulate_configs(seeds=2, n_ops=500)
        assert s["outage_1_remote"]["AllWrite_W5_R1"]["write_avail"] == 0.0
        assert s["healthy_5of5"]["Asym_W4_R2"]["read_p99_ms"] < s["healthy_5of5"]["Majority_W3_R3"]["read_p99_ms"]
        print("quorum_lab self-test: PASS")
        return 0

    summary = simulate_configs(seeds=args.seeds)
    h = summary["healthy_5of5"]
    o = summary["outage_1_remote"]

    h1_read_cut_pct = (1.0 - h["Asym_W4_R2"]["read_p99_ms"] / h["Majority_W3_R3"]["read_p99_ms"]) * 100.0
    h1_write_ratio = h["Asym_W4_R2"]["write_p99_ms"] / h["Majority_W3_R3"]["write_p99_ms"]
    h2_maj_read_inf_pct = (o["Majority_W3_R3"]["read_p99_ms"] / h["Majority_W3_R3"]["read_p99_ms"] - 1.0) * 100.0
    h2_asym_write_inf_pct = (o["Asym_W4_R2"]["write_p99_ms"] / h["Asym_W4_R2"]["write_p99_ms"] - 1.0) * 100.0

    results = {
        "seeds": args.seeds,
        "base_rtt_ms": BASE_RTT_MS.tolist(),
        "summary": summary,
        "derived_metrics": {
            "h1_asym_read_p99_cut_pct": round(h1_read_cut_pct, 2),
            "h1_asym_write_p99_ratio_vs_maj": round(h1_write_ratio, 3),
            "h2_majority_read_p99_inflation_pct": round(h2_maj_read_inf_pct, 2),
            "h2_asym_write_p99_inflation_pct": round(h2_asym_write_inf_pct, 2),
            "h2_allwrite_outage_avail": o["AllWrite_W5_R1"]["write_avail"],
        },
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    cfgs = ["AllWrite_W5_R1", "Asym_W4_R2", "Majority_W3_R3", "WriteFast_W2_R4"]
    x = np.arange(len(cfgs))
    width = 0.34
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=140)

    axes[0].bar(x - width / 2, [h[c]["read_p99_ms"] for c in cfgs], width, label="Read p99", color="#2980b9")
    axes[0].bar(x + width / 2, [h[c]["write_p99_ms"] for c in cfgs], width, label="Write p99", color="#e67e22")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["W5/R1", "W4/R2", "W3/R3", "W2/R4"])
    axes[0].set_title("Healthy 5/5 Regions — Read vs Write p99 (ms)")
    axes[0].set_ylabel("Tail Latency p99 (ms)")
    axes[0].grid(axis="y", alpha=0.25)
    axes[0].legend()

    w_out = [o[c]["write_p99_ms"] if o[c]["write_p99_ms"] is not None else 0 for c in cfgs]
    r_out = [o[c]["read_p99_ms"] for c in cfgs]
    axes[1].bar(x - width / 2, r_out, width, label="Read p99 (Outage)", color="#2980b9")
    axes[1].bar(x + width / 2, w_out, width, label="Write p99 (Outage)", color="#c0392b")
    axes[1].text(0 + width * 0.55, 65, "UNAVAIL\n(0%)", ha="center", va="bottom", fontsize=8, fontweight="bold", color="#c0392b")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["W5/R1", "W4/R2", "W3/R3", "W2/R4"])
    axes[1].set_title("Single-Region Outage (4/5 Alive) — p99 (ms)")
    axes[1].set_ylabel("Tail Latency p99 (ms)")
    axes[1].grid(axis="y", alpha=0.25)
    axes[1].legend()

    fig.suptitle(f"P15 Geo-Distributed Quorum Tail Latency & Outage Resilience ({args.seeds} Seeds)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
