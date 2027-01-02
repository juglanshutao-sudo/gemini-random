#!/usr/bin/env python3
"""Exploratory R&D (P15): Hierarchical Timing Wheel vs Min-Heap & Sorted-List Timer Schedulers."""
import bisect, heapq, json, math, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [11450 + i for i in range(12)]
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

class HierarchicalTimingWheel:
    """2-level hierarchical timing wheel: L0=256 slots (1 tick), L1=256 slots (256 ticks), span=65536 ticks."""
    MAX_SPAN = 65536
    def __init__(self):
        self.now = 0
        self.l0 = [[] for _ in range(256)]
        self.l1 = [[] for _ in range(256)]
        self.cancelled = set()
    def schedule(self, tid, delay):
        d = max(1, delay)
        if d >= self.MAX_SPAN:
            raise ValueError(f"Delay {d} exceeds 2-level wheel span ({self.MAX_SPAN} ticks)")
        exp = self.now + d
        self._place(tid, exp)
    def _place(self, tid, exp):
        delta = exp - self.now
        if delta >= self.MAX_SPAN:
            raise ValueError(f"Delta {delta} exceeds 2-level wheel span ({self.MAX_SPAN} ticks)")
        if delta < 256:
            self.l0[exp & 255].append((exp, tid))
        else:
            self.l1[(exp >> 8) & 255].append((exp, tid))
    def cancel(self, tid):
        self.cancelled.add(tid)
    def advance(self, target):
        fired = []
        while self.now < target:
            self.now += 1
            slot0 = self.now & 255
            if slot0 == 0:
                slot1 = (self.now >> 8) & 255
                cascade = self.l1[slot1]
                self.l1[slot1] = []
                for exp, tid in cascade:
                    if tid in self.cancelled: continue
                    if exp <= self.now:
                        fired.append(tid)
                    else:
                        self.l0[exp & 255].append((exp, tid))
            bucket = self.l0[slot0]
            if bucket:
                self.l0[slot0] = []
                for exp, tid in bucket:
                    if tid not in self.cancelled:
                        fired.append(tid)
        return fired

class MinHeapTimer:
    def __init__(self):
        self.now = 0; self.pq = []; self.cancelled = set()
    def schedule(self, tid, delay):
        heapq.heappush(self.pq, (self.now + max(1, delay), tid))
    def cancel(self, tid):
        self.cancelled.add(tid)
    def advance(self, target):
        self.now = target; fired = []
        while self.pq and self.pq[0][0] <= target:
            _, tid = heapq.heappop(self.pq)
            if tid not in self.cancelled: fired.append(tid)
        return fired

class SortedListTimer:
    def __init__(self):
        self.now = 0; self.arr = []; self.cancelled = set()
    def schedule(self, tid, delay):
        bisect.insort(self.arr, (self.now + max(1, delay), tid))
    def cancel(self, tid):
        self.cancelled.add(tid)
    def advance(self, target):
        self.now = target
        idx = bisect.bisect_right(self.arr, (target, 10**18))
        fired = [tid for _, tid in self.arr[:idx] if tid not in self.cancelled]
        del self.arr[:idx]
        return fired

def run_workload(cls, ops, total_ticks, reps=3):
    times = []
    fired_sorted = None
    for _ in range(reps):
        sched = cls()
        fired_total = []
        t0 = time.perf_counter()
        for tick, adds, cancels in ops:
            fired_total.extend(sched.advance(tick))
            for tid, delay in adds:
                sched.schedule(tid, delay)
            for tid in cancels:
                sched.cancel(tid)
        fired_total.extend(sched.advance(total_ticks))
        times.append((time.perf_counter() - t0) * 1000.0)
        fired_sorted = sorted(fired_total)
    return statistics.median(times), fired_sorted

def gen_dense_workload(seed, n_timers=8000, ticks=2000, cancel_rate=0.35):
    rng = random.Random(seed)
    ops_by_tick = {t: ([], []) for t in range(ticks)}
    for tid in range(n_timers):
        t = rng.randrange(ticks - 300)
        delay = rng.randint(1, 250)
        ops_by_tick[t][0].append((tid, delay))
        if rng.random() < cancel_rate:
            ct = min(ticks - 1, t + rng.randint(1, max(1, delay // 2)))
            ops_by_tick[ct][1].append(tid)
    ops = [(t, ops_by_tick[t][0], ops_by_tick[t][1]) for t in range(ticks) if ops_by_tick[t][0] or ops_by_tick[t][1]]
    return ops, ticks + 300

def gen_sparse_workload(seed, n_timers=300, ticks=20000):
    rng = random.Random(seed)
    ops = []
    for tid in range(n_timers):
        t = rng.randrange(ticks - 500)
        delay = rng.randint(50, 400)
        ops.append((t, [(tid, delay)], []))
    ops.sort(key=lambda x: x[0])
    return ops, ticks + 500

def safe_yerr(means, stds):
    lo = [min(s, m) for m, s in zip(means, stds)]
    return [lo, stds]

def main():
    # Overflow guard self-check
    w_chk = HierarchicalTimingWheel()
    try:
        w_chk.schedule(1, 70000)
        raise AssertionError("Expected ValueError for delay >= 65536")
    except ValueError:
        pass

    # Warmup
    ops_w, tot_w = gen_dense_workload(11400, n_timers=1000, ticks=500)
    run_workload(HierarchicalTimingWheel, ops_w, tot_w, reps=1)
    run_workload(MinHeapTimer, ops_w, tot_w, reps=1)
    run_workload(SortedListTimer, ops_w, tot_w, reps=1)

    dense = {"wheel": [], "heap": [], "sorted_list": []}
    sparse = {"wheel": [], "heap": []}

    for seed in SEEDS:
        ops_d, tot_d = gen_dense_workload(seed)
        tw, fw = run_workload(HierarchicalTimingWheel, ops_d, tot_d)
        th, fh = run_workload(MinHeapTimer, ops_d, tot_d)
        ts, fs = run_workload(SortedListTimer, ops_d, tot_d)
        assert fw == fh == fs, "Exact fired-timer set mismatch!"
        dense["wheel"].append(tw); dense["heap"].append(th); dense["sorted_list"].append(ts)

        ops_s, tot_s = gen_sparse_workload(seed)
        tw2, fw2 = run_workload(HierarchicalTimingWheel, ops_s, tot_s)
        th2, fh2 = run_workload(MinHeapTimer, ops_s, tot_s)
        assert fw2 == fh2, "Sparse fired-timer mismatch!"
        sparse["wheel"].append(tw2); sparse["heap"].append(th2)

    n_sweep = [1000, 3000, 6000, 12000]
    sweep = {"wheel": [], "heap": [], "sorted_list": []}
    sweep_std = {"wheel": [], "heap": [], "sorted_list": []}
    for nt in n_sweep:
        vw, vh, vs = [], [], []
        for seed in SEEDS:
            ops, tot = gen_dense_workload(seed + nt, n_timers=nt, ticks=1500)
            vw.append(run_workload(HierarchicalTimingWheel, ops, tot, reps=3)[0])
            vh.append(run_workload(MinHeapTimer, ops, tot, reps=3)[0])
            vs.append(run_workload(SortedListTimer, ops, tot, reps=3)[0])
        sweep["wheel"].append(sum(vw) / len(vw)); sweep_std["wheel"].append(float(np.std(vw, ddof=1)))
        sweep["heap"].append(sum(vh) / len(vh)); sweep_std["heap"].append(float(np.std(vh, ddof=1)))
        sweep["sorted_list"].append(sum(vs) / len(vs)); sweep_std["sorted_list"].append(float(np.std(vs, ddof=1)))

    t_dense_heap_minus_wheel = paired_t(dense["heap"], dense["wheel"])
    t_dense_sorted_minus_wheel = paired_t(dense["sorted_list"], dense["wheel"])
    t_sparse_heap_minus_wheel = paired_t(sparse["heap"], sparse["wheel"])
    md = {k: sum(v) / len(v) for k, v in dense.items()}
    ms = {k: sum(v) / len(v) for k, v in sparse.items()}

    wheel_wins_dense = md["wheel"] < md["heap"] and t_dense_heap_minus_wheel["significant"]
    wheel_loses_sparse = ms["wheel"] > ms["heap"] and t_sparse_heap_minus_wheel["significant"]
    if wheel_wins_dense and wheel_loses_sparse:
        verdict = "有条件成立"
    elif wheel_wins_dense and not wheel_loses_sparse:
        verdict = "成立"
    elif (md["wheel"] < md["sorted_list"]) and wheel_loses_sparse:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "seeds": SEEDS,
        "verdict": verdict,
        "dense_N8000_T2000_ms": {k: {"mean": md[k], "std": float(np.std(v, ddof=1)), "raw": v} for k, v in dense.items()},
        "sparse_N300_T20000_ms": {k: {"mean": ms[k], "std": float(np.std(v, ddof=1)), "raw": v} for k, v in sparse.items()},
        "paired_t_dense_heap_minus_wheel": t_dense_heap_minus_wheel,
        "paired_t_dense_sorted_minus_wheel": t_dense_sorted_minus_wheel,
        "paired_t_sparse_heap_minus_wheel": t_sparse_heap_minus_wheel,
        "n_sweep": {"N_timers": n_sweep, "means_ms": sweep, "stds_ms": sweep_std}
    }
    with open(os.path.join(os.path.dirname(__file__), "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(14.8, 4.5), dpi=140)
    dm = [md["wheel"], md["heap"], md["sorted_list"]]
    ds = [float(np.std(dense[k], ddof=1)) for k in ("wheel", "heap", "sorted_list")]
    axes[0].bar(["Timing Wheel", "Min-Heap", "Sorted List"], dm, yerr=safe_yerr(dm, ds),
                capsize=4, color=["#2563eb", "#10b981", "#ef4444"], alpha=0.88)
    axes[0].set_ylim(bottom=0)
    axes[0].set_ylabel("Total Runtime (ms)")
    axes[0].set_title("A. Dense Regime (8000 Timers, 2000 Ticks)")
    axes[0].grid(axis="y", alpha=0.3)

    sm = [ms["wheel"], ms["heap"]]
    ss = [float(np.std(sparse[k], ddof=1)) for k in ("wheel", "heap")]
    axes[1].bar(["Timing Wheel", "Min-Heap"], sm, yerr=safe_yerr(sm, ss),
                capsize=4, color=["#2563eb", "#10b981"], alpha=0.88)
    axes[1].set_ylim(bottom=0)
    axes[1].set_ylabel("Total Runtime (ms)")
    axes[1].set_title("B. Sparse Regime (300 Timers, 20000 Ticks)")
    axes[1].grid(axis="y", alpha=0.3)

    for kname, lab, mk, col in (("wheel", "Timing Wheel", "o", "#2563eb"), ("heap", "Min-Heap", "s", "#10b981"), ("sorted_list", "Sorted List", "^", "#ef4444")):
        axes[2].errorbar(n_sweep, sweep[kname], yerr=safe_yerr(sweep[kname], sweep_std[kname]),
                         marker=mk, capsize=3, label=lab, color=col, linewidth=2)
    axes[2].set_ylim(bottom=0)
    axes[2].set_xlabel("Number of Timers N")
    axes[2].set_ylabel("Runtime (ms)")
    axes[2].set_title("C. Scaling with Timer Count N (12 Seeds)")
    axes[2].legend(fontsize=8)
    axes[2].grid(True, alpha=0.3)

    fig.suptitle(f"P15: Hierarchical Timing Wheel vs Min-Heap / Sorted List (12 Seeds) | Verdict: {VERDICT_EN[verdict]}", fontsize=11, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(os.path.dirname(__file__), "benchmark_plot.png"), dpi=140)
    plt.close()
    print(f"P15_DONE verdict={verdict} dense_wheel={md['wheel']:.2f}ms dense_heap={md['heap']:.2f}ms dense_sorted={md['sorted_list']:.2f}ms sparse_wheel={ms['wheel']:.2f}ms sparse_heap={ms['heap']:.2f}ms")

if __name__ == "__main__":
    main()
