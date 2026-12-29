#!/usr/bin/env python3
"""
P15 Exploratory R&D (V3): Microservice Cascading Failure & Circuit Breaker Policies under Downstream Brownout.
- Fixed V2 reviewer findings:
  1. Separate served-request P95 latency from overall (shed-inclusive) P95 latency.
  2. Tag every request with arrival tick (arr_t) & drain in-flight requests cleanly for exact healthy-cohort accounting.
  3. Track explicit is_probe flag in HALF_OPEN so stale pre-open in-flight requests cannot hijack state transitions.
  4. Adaptive_Limit responds to latency inflation (lat > 3) rather than baseline 5% application errors.
  5. Chart bar labels use white bbox to prevent overlap with the 95% reference line.
"""
import argparse
from collections import deque
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def simulate_policy(policy: str, seed: int, ticks: int = 180, req_per_tick: int = 30, max_pool: int = 120) -> dict:
    rng = np.random.default_rng(1500 + seed)
    # Pre-generate per-arrival uniform draws for Common Random Numbers (CRN) across policies!
    err_draws = rng.random((ticks, req_per_tick))

    # in_flight items: (finish_tick, arr_tick, ok, lat, is_probe)
    in_flight: list[tuple[int, int, bool, int, bool]] = []
    served_latencies: list[float] = []
    overall_latencies: list[float] = []
    healthy_ok = 0
    healthy_total = 0
    total_ok = 0
    total_shed = 0

    state = "CLOSED"
    open_until = -1
    consec_fail = 0
    probe_in_flight = False
    win = deque(maxlen=40)
    acl_limit = float(max_pool)

    # Simulate ticks 0..ticks-1 plus drain period
    for t in range(ticks + 20):
        still = []
        for fin, arr_t, ok, lat, is_probe in in_flight:
            if fin <= t:
                served_latencies.append(float(lat))
                overall_latencies.append(float(lat))
                if ok:
                    total_ok += 1
                    if not (40 <= arr_t < 100):
                        healthy_ok += 1
                win.append(0 if ok else 1)

                if policy == "Adaptive_Limit":
                    # Congestion-based AIMD: react to latency inflation, not baseline 5% app errors
                    if lat <= 3 and ok:
                        acl_limit = min(float(max_pool), acl_limit + 0.35)
                    elif lat > 3:
                        acl_limit = max(6.0, acl_limit * 0.85)

                if state == "HALF_OPEN":
                    if is_probe:
                        probe_in_flight = False
                        if ok:
                            state = "CLOSED"
                            consec_fail = 0
                            win.clear()
                        else:
                            state = "OPEN"
                            open_until = t + 8
                elif state == "CLOSED":
                    if policy == "Consec_Breaker":
                        consec_fail = 0 if ok else consec_fail + 1
                        if consec_fail >= 4:
                            state = "OPEN"
                            open_until = t + 8
                    elif policy == "Sliding_Breaker":
                        if len(win) >= 20 and (sum(win) / len(win)) >= 0.40:
                            state = "OPEN"
                            open_until = t + 8
            else:
                still.append((fin, arr_t, ok, lat, is_probe))
        in_flight = still

        if t >= ticks:
            continue

        brownout = 40 <= t < 100
        err_prob = 0.80 if brownout else 0.05
        ds_lat = 10 if brownout else 1

        if state == "OPEN" and t >= open_until:
            state = "HALF_OPEN"
            probe_in_flight = False

        if not brownout:
            healthy_total += req_per_tick

        for r_idx in range(req_per_tick):
            is_probe = False
            if policy in ("Consec_Breaker", "Sliding_Breaker"):
                if state == "OPEN":
                    overall_latencies.append(0.2)
                    total_shed += 1
                    continue
                if state == "HALF_OPEN":
                    if probe_in_flight:
                        overall_latencies.append(0.2)
                        total_shed += 1
                        continue
                    probe_in_flight = True
                    is_probe = True
            elif policy == "Adaptive_Limit":
                if len(in_flight) >= int(acl_limit):
                    overall_latencies.append(0.2)
                    total_shed += 1
                    continue

            if len(in_flight) >= max_pool:
                served_latencies.append(15.0)
                overall_latencies.append(15.0)
                win.append(1)
                if state == "CLOSED":
                    if policy == "Consec_Breaker":
                        consec_fail += 1
                        if consec_fail >= 4:
                            state = "OPEN"
                            open_until = t + 8
                    elif policy == "Sliding_Breaker":
                        if len(win) >= 20 and (sum(win) / len(win)) >= 0.40:
                            state = "OPEN"
                            open_until = t + 8
                continue

            ok = bool(err_draws[t, r_idx] >= err_prob)
            in_flight.append((t + ds_lat, t, ok, ds_lat, is_probe))

    return {
        "served_p95_latency": float(np.percentile(served_latencies, 95)) if served_latencies else 0.0,
        "overall_p95_latency": float(np.percentile(overall_latencies, 95)) if overall_latencies else 0.0,
        "healthy_goodput_pct": 100.0 * healthy_ok / max(1, healthy_total),
        "total_ok": total_ok,
        "total_shed": total_shed,
    }


def run_experiment(seeds: int = 12, out_dir: Path | None = None) -> dict:
    policies = ["No_Breaker", "Consec_Breaker", "Sliding_Breaker", "Adaptive_Limit"]
    store = {p: {"sp95": [], "op95": [], "hgp": [], "ok": []} for p in policies}

    for s in range(seeds):
        for p in policies:
            m = simulate_policy(p, s)
            store[p]["sp95"].append(m["served_p95_latency"])
            store[p]["op95"].append(m["overall_p95_latency"])
            store[p]["hgp"].append(m["healthy_goodput_pct"])
            store[p]["ok"].append(m["total_ok"])

    summary = {}
    for p in policies:
        summary[p] = {
            "mean_served_p95": round(float(np.mean(store[p]["sp95"])), 2),
            "std_served_p95": round(float(np.std(store[p]["sp95"], ddof=1)), 2),
            "mean_overall_p95": round(float(np.mean(store[p]["op95"])), 2),
            "mean_healthy_goodput_pct": round(float(np.mean(store[p]["hgp"])), 2),
            "std_healthy_goodput_pct": round(float(np.std(store[p]["hgp"], ddof=1)), 2),
            "mean_total_ok": round(float(np.mean(store[p]["ok"])), 1),
        }

    nb_sp95 = summary["No_Breaker"]["mean_served_p95"]
    sl_sp95 = summary["Sliding_Breaker"]["mean_served_p95"]
    co_sp95 = summary["Consec_Breaker"]["mean_served_p95"]
    res = {
        "seeds": seeds,
        "summary": summary,
        "derived_metrics": {
            "h1_sliding_served_p95_cut_pct_vs_nobreaker": round((nb_sp95 - sl_sp95) / max(nb_sp95, 1e-9) * 100.0, 2),
            "h1_consec_served_p95_cut_pct_vs_nobreaker": round((nb_sp95 - co_sp95) / max(nb_sp95, 1e-9) * 100.0, 2),
            "h2_sliding_healthy_goodput_pct": summary["Sliding_Breaker"]["mean_healthy_goodput_pct"],
            "h2_consec_healthy_goodput_loss_vs_ideal95_pct": round(95.0 - summary["Consec_Breaker"]["mean_healthy_goodput_pct"], 2),
        },
    }

    if out_dir is not None:
        (out_dir / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.6), dpi=150)
        labels = ["No\nBreaker", "Consecutive\nBreaker", "Sliding-Win\nBreaker", "Adaptive\nLimit"]
        colors = ["#e75a4b", "#f39c12", "#28b463", "#2e86c1"]

        m1 = [summary[p]["mean_served_p95"] for p in policies]
        s1 = [summary[p]["std_served_p95"] for p in policies]
        b1 = axes[0].bar(labels, m1, yerr=s1, capsize=5, color=colors, width=0.55)
        axes[0].set_title("Served-Request P95 Latency (Excl. Fast-Fails)", fontsize=11)
        axes[0].set_ylabel("Served P95 Latency (ticks)")
        axes[0].set_ylim(0, max(m1) * 1.28)
        axes[0].grid(axis="y", alpha=0.25)
        for bar, mv, sv in zip(b1, m1, s1):
            axes[0].text(bar.get_x() + bar.get_width() / 2, mv + sv + 0.45, f"{mv:.1f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

        m2 = [summary[p]["mean_healthy_goodput_pct"] for p in policies]
        s2 = [summary[p]["std_healthy_goodput_pct"] for p in policies]
        b2 = axes[1].bar(labels, m2, yerr=s2, capsize=5, color=colors, width=0.55)
        axes[1].axhline(95.0, color="#333", linestyle="--", linewidth=1.1, label="Theoretical Max (95%)")
        axes[1].set_title("Healthy-Cohort Goodput Preservation (Arrival-Tagged)", fontsize=11)
        axes[1].set_ylabel("Healthy-Cohort Goodput (%)")
        axes[1].set_ylim(0, 114)
        axes[1].grid(axis="y", alpha=0.25)
        axes[1].legend(loc="lower right", fontsize=8.5)
        for bar, mv, sv in zip(b2, m2, s2):
            axes[1].text(
                bar.get_x() + bar.get_width() / 2, mv + sv + 2.2, f"{mv:.1f}%",
                ha="center", va="bottom", fontsize=9, fontweight="bold",
                bbox=dict(facecolor="white", edgecolor="none", pad=1.2, alpha=0.88),
            )

        fig.suptitle(f"P15 Microservice Circuit Breaker vs Adaptive Limit under Brownout ({seeds} Seeds, V3)", fontsize=12, fontweight="bold")
        fig.tight_layout()
        fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
        plt.close(fig)
    return res


def run_self_tests() -> int:
    m_nb = simulate_policy("No_Breaker", 0)
    m_sl = simulate_policy("Sliding_Breaker", 0)
    assert m_sl["served_p95_latency"] < m_nb["served_p95_latency"]
    assert m_sl["healthy_goodput_pct"] > 75.0
    print(f"cb_lab self-test: PASS (nb_sp95={m_nb['served_p95_latency']:.1f}, sl_sp95={m_sl['served_p95_latency']:.1f}, sl_hgp={m_sl['healthy_goodput_pct']:.1f}%)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=12)
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    res = run_experiment(args.seeds, Path(__file__).resolve().parent)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
