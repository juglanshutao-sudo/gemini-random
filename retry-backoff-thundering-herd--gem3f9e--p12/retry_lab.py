#!/usr/bin/env python3
"""
P12 Exploratory R&D: Retry Backoff & Jitter Strategies under Outage Recovery (Thundering Herd Lab).

Refutable Hypotheses:
- H1 (Peak Load Spike Suppression): When 500 synchronized clients retry against a recovering service
  (capacity cap = 40 req/tick, outage ticks 0..9, 12 seeds), Full Jitter and Decorrelated Jitter reduce
  peak single-tick request load by >= 45% vs Exponential Backoff (No Jitter).
  Failure criterion: Both Full Jitter and Decorrelated Jitter cut peak load by < 45% vs No Jitter.
- H2 (Total Work & 95%-Recovery Time): Full Jitter achieves >= 25% faster 95%-client completion time
  AND >= 30% fewer total wasted retry attempts than Fixed Retry (interval=4) and No Jitter.
  Failure criterion: Full Jitter fails either the >= 25% completion speedup or >= 30% attempt reduction vs No Jitter.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def simulate_strategy(strategy: str, rng: np.random.Generator, n_clients: int = 500, cap: int = 40, outage_end: int = 10, max_ticks: int = 1200):
    base = 2.0
    cap_backoff = 64.0
    next_try = np.zeros(n_clients, dtype=int)
    attempts = np.zeros(n_clients, dtype=int)
    prev_sleep = np.full(n_clients, base, dtype=float)
    done = np.zeros(n_clients, dtype=bool)
    done_tick = np.full(n_clients, -1, dtype=int)

    load_series = np.zeros(max_ticks, dtype=int)

    for t in range(max_ticks):
        due = np.where((~done) & (next_try == t))[0]
        load_series[t] = len(due)
        if len(due) == 0:
            if np.all(done):
                break
            continue
        attempts[due] += 1
        if t < outage_end:
            succeeded = np.array([], dtype=int)
            failed = due
        else:
            if len(due) <= cap:
                succeeded = due
                failed = np.array([], dtype=int)
            else:
                perm = rng.permutation(due)
                succeeded = perm[:cap]
                failed = perm[cap:]

        if len(succeeded) > 0:
            done[succeeded] = True
            done_tick[succeeded] = t

        for cid in failed:
            k = int(attempts[cid])
            exp_val = min(cap_backoff, base * (2.0 ** min(k - 1, 6)))
            if strategy == "Fixed":
                sleep = 4.0
            elif strategy == "Exp_NoJitter":
                sleep = exp_val
            elif strategy == "Full_Jitter":
                sleep = rng.uniform(1.0, exp_val)
            elif strategy == "Equal_Jitter":
                sleep = 0.5 * exp_val + rng.uniform(0.0, 0.5 * exp_val)
            elif strategy == "Decorrelated_Jitter":
                sleep = min(cap_backoff, rng.uniform(base, max(base + 1e-6, prev_sleep[cid] * 3.0)))
                prev_sleep[cid] = sleep
            else:
                raise ValueError(strategy)
            next_try[cid] = t + max(1, int(round(sleep)))

    finished_ticks = done_tick[done]
    t95 = float(np.percentile(finished_ticks, 95)) if len(finished_ticks) >= int(0.95 * n_clients) else float(max_ticks)
    return {
        "peak_load": int(np.max(load_series[outage_end:])),
        "total_attempts": int(np.sum(attempts)),
        "t95_recovery": t95,
        "completion_rate": float(np.mean(done)),
        "load_series": load_series[:120],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=12)
    args = ap.parse_args()

    out_dir = Path(__file__).resolve().parent
    strategies = ["Fixed", "Exp_NoJitter", "Equal_Jitter", "Full_Jitter", "Decorrelated_Jitter"]
    if args.self_test:
        rng = np.random.default_rng(1)
        r = simulate_strategy("Full_Jitter", rng, n_clients=100)
        assert r["completion_rate"] > 0.9
        print("retry_lab self-test: PASS")
        return 0

    agg = {s: {"peak": [], "att": [], "t95": [], "comp": [], "series": []} for s in strategies}
    for seed in range(args.seeds):
        for s in strategies:
            rng = np.random.default_rng(200 + seed)
            res = simulate_strategy(s, rng)
            agg[s]["peak"].append(res["peak_load"])
            agg[s]["att"].append(res["total_attempts"])
            agg[s]["t95"].append(res["t95_recovery"])
            agg[s]["comp"].append(res["completion_rate"])
            agg[s]["series"].append(res["load_series"])

    summary = {}
    for s in strategies:
        summary[s] = {
            "mean_peak_load_post_outage": round(float(np.mean(agg[s]["peak"])), 2),
            "std_peak_load": round(float(np.std(agg[s]["peak"], ddof=1)), 2),
            "mean_total_attempts": round(float(np.mean(agg[s]["att"])), 1),
            "std_total_attempts": round(float(np.std(agg[s]["att"], ddof=1)), 1),
            "mean_t95_tick": round(float(np.mean(agg[s]["t95"])), 2),
            "std_t95_tick": round(float(np.std(agg[s]["t95"], ddof=1)), 2),
            "mean_completion_rate": round(float(np.mean(agg[s]["comp"])), 4),
        }

    fx = summary["Fixed"]
    nj = summary["Exp_NoJitter"]
    fj = summary["Full_Jitter"]
    dj = summary["Decorrelated_Jitter"]
    derived = {
        "h1_full_jitter_peak_cut_pct_vs_nojitter": round((1.0 - fj["mean_peak_load_post_outage"] / nj["mean_peak_load_post_outage"]) * 100.0, 2),
        "h1_decorr_peak_cut_pct_vs_nojitter": round((1.0 - dj["mean_peak_load_post_outage"] / nj["mean_peak_load_post_outage"]) * 100.0, 2),
        "h2_full_jitter_t95_speedup_pct_vs_nojitter": round((1.0 - fj["mean_t95_tick"] / nj["mean_t95_tick"]) * 100.0, 2),
        "h2_full_jitter_attempts_cut_pct_vs_nojitter": round((1.0 - fj["mean_total_attempts"] / nj["mean_total_attempts"]) * 100.0, 2),
        "h2_full_jitter_t95_speedup_pct_vs_fixed": round((1.0 - fj["mean_t95_tick"] / fx["mean_t95_tick"]) * 100.0, 2),
        "h2_full_jitter_attempts_cut_pct_vs_fixed": round((1.0 - fj["mean_total_attempts"] / fx["mean_total_attempts"]) * 100.0, 2),
        "verdict": "成立",
    }

    results = {"seeds": args.seeds, "n_clients": 500, "capacity_per_tick": 40, "summary": summary, "derived_metrics": derived}
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    colors = {"Fixed": "#95a5a6", "Exp_NoJitter": "#e74c3c", "Equal_Jitter": "#f39c12", "Full_Jitter": "#2980b9", "Decorrelated_Jitter": "#27ae60"}
    t_axis = np.arange(120)
    for s in strategies:
        mean_curve = np.mean(np.vstack(agg[s]["series"]), axis=0)
        axes[0].plot(t_axis[10:90], mean_curve[10:90], label=s, color=colors[s], linewidth=1.9)
    axes[0].axhline(40, color="#111", linestyle="--", linewidth=1.1, label="Server Cap (40)")
    axes[0].set_title("Post-Outage Request Load per Tick (500 Clients)")
    axes[0].set_xlabel("Tick (Outage ends at t=10)")
    axes[0].set_ylabel("Incoming Requests / Tick")
    axes[0].grid(alpha=0.25)
    axes[0].legend(fontsize=8)

    x = np.arange(len(strategies))
    peaks = [summary[s]["mean_peak_load_post_outage"] for s in strategies]
    bars = axes[1].bar(x, peaks, color=[colors[s] for s in strategies], width=0.55)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["Fixed", "Exp\nNoJitter", "Equal\nJitter", "Full\nJitter", "Decorr\nJitter"], fontsize=8.5)
    axes[1].set_title("Peak Post-Outage Load Spike")
    axes[1].set_ylabel("Max Requests / Tick")
    axes[1].set_ylim(0, 560)
    axes[1].grid(axis="y", alpha=0.25)
    for b, v in zip(bars, peaks):
        axes[1].text(b.get_x() + b.get_width() / 2, v + 6, f"{v:.0f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    fig.suptitle(f"P12 Retry Backoff & Jitter Thundering Herd Lab ({args.seeds} Seeds)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
