#!/usr/bin/env python3
"""Exploratory R&D (P12): Sliding Window Counter vs Fixed Window, Sliding Log, Token Bucket & Leaky Bucket Rate Limiters."""
import collections, json, math, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [11420 + i for i in range(12)]
T_CRIT_11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    mean_d = sum(d) / n
    var_d = sum((x - mean_d) ** 2 for x in d) / (n - 1)
    if var_d <= 1e-18:
        t_val = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(float("inf"), mean_d)
    else:
        t_val = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_val, "df": n - 1, "t_crit": T_CRIT_11, "significant": abs(t_val) > T_CRIT_11}

class FixedWindow:
    def __init__(self, limit, window):
        self.limit, self.window = limit, window
        self.win_id = -1; self.count = 0
    def allow(self, ts):
        wid = int(ts // self.window)
        if wid != self.win_id:
            self.win_id = wid; self.count = 0
        if self.count < self.limit:
            self.count += 1; return True
        return False
    def mem_units(self): return 2

class SlidingWindowLog:
    def __init__(self, limit, window):
        self.limit, self.window = limit, window
        self.q = collections.deque()
        self.max_q = 0
    def allow(self, ts):
        cutoff = ts - self.window
        while self.q and self.q[0] <= cutoff:
            self.q.popleft()
        if len(self.q) < self.limit:
            self.q.append(ts)
            if len(self.q) > self.max_q: self.max_q = len(self.q)
            return True
        return False
    def mem_units(self): return max(1, self.max_q)

class SlidingWindowCounter:
    def __init__(self, limit, window):
        self.limit, self.window = limit, window
        self.cur_id = -1; self.cur_cnt = 0; self.prev_cnt = 0
    def allow(self, ts):
        wid = int(ts // self.window)
        if wid != self.cur_id:
            self.prev_cnt = self.cur_cnt if wid == self.cur_id + 1 else 0
            self.cur_cnt = 0; self.cur_id = wid
        frac = (ts - wid * self.window) / self.window
        est = self.prev_cnt * (1.0 - frac) + self.cur_cnt
        if est < self.limit:
            self.cur_cnt += 1; return True
        return False
    def mem_units(self): return 3

class TokenBucket:
    def __init__(self, limit, window):
        self.cap = float(limit); self.rate = limit / window
        self.tokens = float(limit); self.last = 0.0
    def allow(self, ts):
        if ts > self.last:
            self.tokens = min(self.cap, self.tokens + (ts - self.last) * self.rate)
            self.last = ts
        if self.tokens >= 1.0:
            self.tokens -= 1.0; return True
        return False
    def mem_units(self): return 2

class LeakyBucket:
    """GCRA / Leaky-bucket meter with queue capacity=limit and constant drain rate=limit/window."""
    def __init__(self, limit, window):
        self.cap = float(limit); self.drain_rate = limit / window
        self.water = 0.0; self.last = 0.0
    def allow(self, ts):
        if ts > self.last:
            self.water = max(0.0, self.water - (ts - self.last) * self.drain_rate)
            self.last = ts
        if self.water + 1.0 <= self.cap:
            self.water += 1.0; return True
        return False
    def mem_units(self): return 2

def max_sliding_burst(accepted_ts, window):
    q = collections.deque()
    best = 0
    for t in accepted_ts:
        q.append(t)
        while q and q[0] <= t - window:
            q.popleft()
        if len(q) > best: best = len(q)
    return best

def gen_boundary_burst_trace(seed, n_windows=15, window=1.0, limit=50):
    rng = random.Random(seed)
    ts = []
    for w in range(n_windows):
        for _ in range(int(limit * 1.1)):
            ts.append(w * window + rng.uniform(0.86, 0.995) * window)
        for _ in range(int(limit * 1.1)):
            ts.append((w + 1) * window + rng.uniform(0.005, 0.14) * window)
    ts.sort()
    return ts

def safe_yerr(means, stds):
    lo = [min(s, m) for m, s in zip(means, stds)]
    return [lo, stds]

def main():
    limit, window = 50, 1.0
    algos = {
        "fixed_window": FixedWindow,
        "sliding_counter": SlidingWindowCounter,
        "sliding_log": SlidingWindowLog,
        "token_bucket": TokenBucket,
        "leaky_bucket": LeakyBucket,
    }
    # Warmup
    warm_trace = gen_boundary_burst_trace(11400, n_windows=5, window=window, limit=limit)
    for cls in algos.values():
        rl = cls(limit, window)
        for t in warm_trace:
            rl.allow(t)

    overshoot = {k: [] for k in algos}
    latency_us = {k: [] for k in algos}
    mem_peak = {k: [] for k in algos}
    false_reject_vs_log = []

    for seed in SEEDS:
        trace = gen_boundary_burst_trace(seed, n_windows=15, window=window, limit=limit)
        acc_map = {}
        for name, cls in algos.items():
            lat_reps = []
            acc = None
            mem_u = 0
            for _ in range(3):
                rl = cls(limit, window)
                t0 = time.perf_counter()
                acc = [t for t in trace if rl.allow(t)]
                lat_reps.append(((time.perf_counter() - t0) * 1e6) / len(trace))
                mem_u = rl.mem_units()
            mb = max_sliding_burst(acc, window)
            overshoot[name].append(max(0.0, (mb - limit) / limit * 100.0))
            latency_us[name].append(statistics.median(lat_reps))
            mem_peak[name].append(mem_u)
            acc_map[name] = acc
        assert overshoot["sliding_log"][-1] == 0.0
        false_reject_vs_log.append(max(0.0, (len(acc_map["sliding_log"]) - len(acc_map["sliding_counter"])) / max(1, len(acc_map["sliding_log"])) * 100.0))

    t_over_fw_vs_swc = paired_t(overshoot["fixed_window"], overshoot["sliding_counter"])
    t_over_tb_vs_swc = paired_t(overshoot["token_bucket"], overshoot["sliding_counter"])
    t_lat_log_vs_swc = paired_t(latency_us["sliding_log"], latency_us["sliding_counter"])
    means_over = {k: sum(v) / len(v) for k, v in overshoot.items()}
    means_lat = {k: sum(v) / len(v) for k, v in latency_us.items()}
    means_mem = {k: sum(v) / len(v) for k, v in mem_peak.items()}

    # Honest verdict: Sliding Window Counter reduces boundary burst overshoot sharply vs Fixed Window in O(1) memory,
    # while still exhibiting non-zero approximation overshoot (~29%) under concentrated edge bursts compared to exact Sliding Log (0%).
    if means_over["sliding_counter"] < means_over["fixed_window"] * 0.35 and t_over_fw_vs_swc["significant"] and means_mem["sliding_counter"] <= 4:
        verdict = "有条件成立" if means_over["sliding_counter"] > 0.0 else "成立"
    else:
        verdict = "部分成立"

    out = {
        "seeds": SEEDS,
        "verdict": verdict,
        "overshoot_pct": {k: {"mean": means_over[k], "std": float(np.std(v, ddof=1)), "raw": v} for k, v in overshoot.items()},
        "latency_us_per_req": {k: {"mean": means_lat[k], "std": float(np.std(v, ddof=1)), "raw": v} for k, v in latency_us.items()},
        "memory_units": {k: {"mean": means_mem[k], "raw": v} for k, v in mem_peak.items()},
        "paired_t_overshoot_fw_minus_swc": t_over_fw_vs_swc,
        "paired_t_overshoot_tb_minus_swc": t_over_tb_vs_swc,
        "paired_t_latency_log_minus_swc": t_lat_log_vs_swc,
        "mean_false_reject_vs_log_pct": sum(false_reject_vs_log) / len(false_reject_vs_log),
    }
    with open(os.path.join(os.path.dirname(__file__), "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6), dpi=140)
    labels = ["Fixed\nWin", "Sliding\nCnt", "Sliding\nLog", "Token\nBkt", "Leaky\nBkt"]
    keys = ["fixed_window", "sliding_counter", "sliding_log", "token_bucket", "leaky_bucket"]
    cols = ["#ef4444", "#2563eb", "#10b981", "#f59e0b", "#8b5cf6"]

    over_m = [means_over[k] for k in keys]
    over_s = [float(np.std(overshoot[k], ddof=1)) for k in keys]
    bars0 = axes[0].bar(labels, over_m, yerr=safe_yerr(over_m, over_s), capsize=4, color=cols, alpha=0.88)
    axes[0].set_ylim(bottom=0, top=max(over_m) * 1.18)
    axes[0].set_ylabel("Max Boundary Burst Overshoot (%)")
    axes[0].set_title("A. Boundary-Burst Overshoot (Lower Better)")
    axes[0].grid(axis="y", alpha=0.3)
    for bar, val in zip(bars0, over_m):
        axes[0].text(bar.get_x() + bar.get_width() / 2, val + 2.2, f"{val:.1f}%", ha="center", va="bottom", fontsize=8)

    lat_m = [means_lat[k] for k in keys]
    lat_s = [float(np.std(latency_us[k], ddof=1)) for k in keys]
    axes[1].bar(labels, lat_m, yerr=safe_yerr(lat_m, lat_s), capsize=4, color=cols, alpha=0.88)
    axes[1].set_ylim(bottom=0)
    axes[1].set_ylabel("Latency per Request (us)")
    axes[1].set_title("B. Per-Request CPU Latency (Median of 3)")
    axes[1].grid(axis="y", alpha=0.3)

    axes[2].bar(labels, [means_mem[k] for k in keys], color=cols, alpha=0.88)
    axes[2].set_ylim(bottom=0)
    axes[2].set_ylabel("Peak State Entries per Key")
    axes[2].set_title("C. Memory Footprint (O(1) vs O(Limit))")
    axes[2].grid(axis="y", alpha=0.3)

    fig.suptitle(f"P12: Sliding Window Counter vs Fixed / Log / Token / Leaky Bucket (12 Seeds) | Verdict: {VERDICT_EN[verdict]}", fontsize=11, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(os.path.dirname(__file__), "benchmark_plot.png"), dpi=140)
    plt.close()
    print(f"P12_DONE verdict={verdict} fw_over={means_over['fixed_window']:.1f}% swc_over={means_over['sliding_counter']:.1f}% log_over={means_over['sliding_log']:.1f}% leaky_over={means_over['leaky_bucket']:.1f}%")

if __name__ == "__main__":
    main()
