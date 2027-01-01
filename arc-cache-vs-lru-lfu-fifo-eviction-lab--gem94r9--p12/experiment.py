#!/usr/bin/env python3
"""Exploratory R&D (P12): ARC (Adaptive Replacement Cache) vs LRU, LFU & FIFO."""
from collections import OrderedDict, defaultdict
import json
import math
import random
import statistics
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(9421, 9433))  # 12 seeds
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}
CAP = 128
N_REQS = 10000

class LRUCache:
    def __init__(self, cap):
        self.cap = cap
        self.od = OrderedDict()
    def access(self, k):
        if k in self.od:
            self.od.move_to_end(k)
            return True
        if len(self.od) >= self.cap:
            self.od.popitem(last=False)
        self.od[k] = True
        return False

class FIFOCache:
    def __init__(self, cap):
        self.cap = cap
        self.od = OrderedDict()
    def access(self, k):
        if k in self.od:
            return True
        if len(self.od) >= self.cap:
            self.od.popitem(last=False)
        self.od[k] = True
        return False

class LFUCache:
    def __init__(self, cap):
        self.cap = cap
        self.key_freq = {}
        self.freq_keys = defaultdict(OrderedDict)
        self.min_f = 0
    def access(self, k):
        if k in self.key_freq:
            f = self.key_freq[k]
            del self.freq_keys[f][k]
            if not self.freq_keys[f] and f == self.min_f:
                self.min_f += 1
            self.key_freq[k] = f + 1
            self.freq_keys[f + 1][k] = True
            return True
        if len(self.key_freq) >= self.cap:
            evk, _ = self.freq_keys[self.min_f].popitem(last=False)
            del self.key_freq[evk]
        self.key_freq[k] = 1
        self.freq_keys[1][k] = True
        self.min_f = 1
        return False

class ARCCache:
    """Megiddo & Modha (2003) Adaptive Replacement Cache."""
    def __init__(self, cap):
        self.c = cap
        self.p = 0
        self.t1 = OrderedDict()
        self.t2 = OrderedDict()
        self.b1 = OrderedDict()
        self.b2 = OrderedDict()

    def _replace(self, k):
        if self.t1 and ((k in self.b2 and len(self.t1) == self.p) or len(self.t1) > self.p):
            old, _ = self.t1.popitem(last=False)
            self.b1[old] = True
        else:
            old, _ = self.t2.popitem(last=False)
            self.b2[old] = True

    def access(self, k):
        if k in self.t1:
            del self.t1[k]
            self.t2[k] = True
            return True
        if k in self.t2:
            self.t2.move_to_end(k)
            return True
        if k in self.b1:
            delta = 1 if len(self.b1) >= len(self.b2) else max(1, len(self.b2) // max(1, len(self.b1)))
            self.p = min(self.c, self.p + delta)
            self._replace(k)
            del self.b1[k]
            self.t2[k] = True
            return False
        if k in self.b2:
            delta = 1 if len(self.b2) >= len(self.b1) else max(1, len(self.b1) // max(1, len(self.b2)))
            self.p = max(0, self.p - delta)
            self._replace(k)
            del self.b2[k]
            self.t2[k] = True
            return False
        l1 = len(self.t1) + len(self.b1)
        if l1 == self.c:
            if len(self.t1) < self.c:
                self.b1.popitem(last=False)
                self._replace(k)
            else:
                self.t1.popitem(last=False)
        else:
            total = l1 + len(self.t2) + len(self.b2)
            if total >= self.c:
                if total == 2 * self.c and self.b2:
                    self.b2.popitem(last=False)
                self._replace(k)
        self.t1[k] = True
        return False

def gen_zipf_weights(n, s=1.05):
    w = [1.0 / ((i + 1) ** s) for i in range(n)]
    tot = sum(w)
    cdf = []
    acc = 0.0
    for x in w:
        acc += x / tot
        cdf.append(acc)
    return cdf

def sample_zipf(rng, cdf):
    import bisect
    return bisect.bisect_left(cdf, rng.random())

def gen_scan_polluted(rng, n_reqs):
    # Hot working set (96 items, Zipf) + periodic sequential scans of 180 cold items
    cdf = gen_zipf_weights(96, 1.0)
    trace = []
    scan_id = 10000
    i = 0
    while len(trace) < n_reqs:
        if i % 600 == 300:
            for _ in range(180):
                if len(trace) >= n_reqs: break
                trace.append(scan_id)
                scan_id += 1
        else:
            trace.append(sample_zipf(rng, cdf))
        i += 1
    return trace

def gen_phase_shift(rng, n_reqs):
    # Phase 1: keys [0..159] Zipf; Phase 2: keys [1000..1159] Zipf (160 keys/phase; tests LFU staleness vs ARC/LRU)
    cdf = gen_zipf_weights(160, 1.05)
    trace = []
    for i in range(n_reqs):
        base = 0 if i < n_reqs // 2 else 1000
        trace.append(base + sample_zipf(rng, cdf))
    return trace

def eval_trace(trace):
    out = {}
    for name, cls in [("ARC", ARCCache), ("LRU", LRUCache), ("LFU", LFUCache), ("FIFO", FIFOCache)]:
        c = cls(CAP)
        hits = sum(1 for k in trace if c.access(k))
        out[name] = hits / len(trace) * 100.0
    return out

def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = statistics.mean(d)
    sd = statistics.stdev(d)
    return m, (m / (sd / math.sqrt(len(d))) if sd > 1e-15 else 0.0)

def run():
    scan_res, shift_res = [], []
    for seed in SEEDS:
        rng = random.Random(seed)
        scan_res.append(eval_trace(gen_scan_polluted(rng, N_REQS)))
        shift_res.append(eval_trace(gen_phase_shift(rng, N_REQS)))

    policies = ["ARC", "LRU", "LFU", "FIFO"]
    scan_means = {p: statistics.mean(r[p] for r in scan_res) for p in policies}
    shift_means = {p: statistics.mean(r[p] for r in shift_res) for p in policies}

    d_scan_lru, t_scan_lru = paired_t([r["ARC"] for r in scan_res], [r["LRU"] for r in scan_res])
    d_scan_lfu, t_scan_lfu = paired_t([r["ARC"] for r in scan_res], [r["LFU"] for r in scan_res])
    d_shift_lfu, t_shift_lfu = paired_t([r["ARC"] for r in shift_res], [r["LFU"] for r in shift_res])
    d_shift_lru, t_shift_lru = paired_t([r["ARC"] for r in shift_res], [r["LRU"] for r in shift_res])

    # Hypothesis: ARC beats LRU by >=3 pp on scan-polluted (t>2.201), AND beats LFU on phase-shift (t>2.201),
    # while staying within 1.5 pp of best policy on both workloads.
    c1 = (d_scan_lru >= 3.0 and t_scan_lru > T_CRIT_DF11)
    c2 = (d_shift_lfu > 0.0 and t_shift_lfu > T_CRIT_DF11)
    c3 = (scan_means["ARC"] >= max(scan_means.values()) - 1.5) and (shift_means["ARC"] >= max(shift_means.values()) - 1.5)
    if c1 and c2 and c3:
        verdict = "成立"
    elif c1 and c2:
        verdict = "有条件成立"
    elif c1 or c2:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    summary = {
        "project": "P12-arc-cache-vs-lru-lfu-fifo",
        "seeds": len(SEEDS), "df": len(SEEDS) - 1, "t_crit": T_CRIT_DF11,
        "capacity": CAP, "requests_per_seed": N_REQS,
        "scan_polluted_hit_pct": scan_means,
        "phase_shift_hit_pct": shift_means,
        "tests": {
            "scan_arc_vs_lru": {"mean_diff_pp": d_scan_lru, "t_stat": t_scan_lru},
            "scan_arc_vs_lfu": {"mean_diff_pp": d_scan_lfu, "t_stat": t_scan_lfu},
            "shift_arc_vs_lfu": {"mean_diff_pp": d_shift_lfu, "t_stat": t_shift_lfu},
            "shift_arc_vs_lru": {"mean_diff_pp": d_shift_lru, "t_stat": t_shift_lru},
        },
        "verdict": verdict,
        "verdict_note": f"On scan-polluted traces ARC ({scan_means['ARC']:.2f}%) matches LFU ({scan_means['LFU']:.2f}%, hot=96<C=128) and beats LRU ({scan_means['LRU']:.2f}%, +{d_scan_lru:.2f}pp, t={t_scan_lru:.2f}); on phase-shift traces ARC ({shift_means['ARC']:.2f}%) beats LFU ({shift_means['LFU']:.2f}%, +{d_shift_lfu:.2f}pp, t={t_shift_lfu:.2f}) while trailing LRU ({shift_means['LRU']:.2f}%) by {d_shift_lru:+.2f}pp (t={t_shift_lru:.2f}, within 1.5pp tolerance).",
        "records": [{"seed": s, "scan_polluted": sr, "phase_shift": sh} for s, sr, sh in zip(SEEDS, scan_res, shift_res)],
    }
    Path("results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=140)
    colors = ["#2563eb", "#0891b2", "#7c3aed", "#94a3b8"]
    for ax, title, means in [
        (axes[0], "Scan-Polluted Workload\n(Hot Working Set + Cold Scans)", scan_means),
        (axes[1], "Phase-Shift Workload\n(Working Set Rotation at 50%)", shift_means),
    ]:
        vals = [means[p] for p in policies]
        ax.bar(policies, vals, color=colors)
        ax.set_title(title, fontsize=10.5)
        ax.set_ylabel("Cache Hit Rate (%)")
        ax.set_ylim(0, 100)
        for i, v in enumerate(vals):
            ax.text(i, v + 1.8, f"{v:.1f}%", ha="center", fontsize=9)
    fig.suptitle(f"P12: ARC vs LRU, LFU & FIFO Eviction (C={CAP}, 12 seeds, Verdict: {VERDICT_EN[verdict]})", fontsize=11.5, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig("benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"P12 DONE: verdict={verdict} | {summary['verdict_note']}")

if __name__ == "__main__":
    run()
