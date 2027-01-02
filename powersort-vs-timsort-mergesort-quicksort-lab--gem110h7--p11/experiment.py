#!/usr/bin/env python3
"""Powersort vs Timsort-Policy vs Bottom-Up Mergesort vs 3-Way Quicksort (gem110h7--p11)."""
import json, math, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "sd_diff": 0.0, "t_stat": 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e9, mean_d),
                "significant": abs(mean_d) > 1e-18, "deterministic": True}
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {"mean_diff": mean_d, "sd_diff": math.sqrt(var_d), "t_stat": t_stat,
            "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}

def detect_runs(arr):
    n = len(arr)
    runs = []
    i = 0
    while i < n:
        start = i
        i += 1
        if i < n:
            if arr[i] < arr[i - 1]:
                while i < n and arr[i] < arr[i - 1]:
                    i += 1
                arr[start:i] = reversed(arr[start:i])
            else:
                while i < n and arr[i] >= arr[i - 1]:
                    i += 1
        runs.append((start, i))
    return runs

def merge_slices(arr, l, m, r, stats):
    left = arr[l:m]
    right = arr[m:r]
    stats["moves"] += (m - l) + (r - m)
    i = j = 0
    k = l
    nl, nr = len(left), len(right)
    while i < nl and j < nr:
        stats["comps"] += 1
        if left[i] <= right[j]:
            arr[k] = left[i]; i += 1
        else:
            arr[k] = right[j]; j += 1
        k += 1
    while i < nl:
        arr[k] = left[i]; i += 1; k += 1
    while j < nr:
        arr[k] = right[j]; j += 1; k += 1

def node_power(n, s1, e1, s2, e2):
    # Munro & Wild (2018) Powersort node power
    n1 = e1 - s1
    n2 = e2 - s2
    a = (2 * s1 + n1)
    b = (2 * s2 + n2)
    two_n = 2 * n
    assert 0 <= a < b < two_n, f"Invalid adjacent runs: a={a}, b={b}, two_n={two_n}"
    p = 0
    while True:
        p += 1
        if a >= two_n:
            a -= two_n
            b -= two_n
        a <<= 1
        b <<= 1
        if (a >= two_n) != (b >= two_n):
            return p

def powersort(data):
    arr = list(data)
    n = len(arr)
    stats = {"moves": 0, "comps": 0}
    runs = detect_runs(arr)
    stack = []  # (start, end, power)
    for idx, (s, e) in enumerate(runs):
        if not stack:
            stack.append((s, e, 0))
            continue
        ps, pe, pp = stack[-1]
        pwr = node_power(n, ps, pe, s, e)
        while len(stack) >= 2 and stack[-2][2] > pwr:
            s2, e2, _ = stack.pop()
            s1, e1, p1 = stack.pop()
            merge_slices(arr, s1, e1, e2, stats)
            stack.append((s1, e2, p1))
        s_top, e_top, _ = stack.pop()
        stack.append((s_top, e_top, pwr))
        stack.append((s, e, 0))
    while len(stack) > 1:
        s2, e2, _ = stack.pop()
        s1, e1, p1 = stack.pop()
        merge_slices(arr, s1, e1, e2, stats)
        stack.append((s1, e2, p1))
    return arr, stats

def timsort_policy(data):
    arr = list(data)
    stats = {"moves": 0, "comps": 0}
    runs = detect_runs(arr)
    stack = []
    for s, e in runs:
        stack.append((s, e))
        while len(stack) > 1:
            m = len(stack)
            if m >= 3:
                A = stack[m - 3][1] - stack[m - 3][0]
                B = stack[m - 2][1] - stack[m - 2][0]
                C = stack[m - 1][1] - stack[m - 1][0]
                if A <= B + C:
                    if A < C:
                        s2, e2 = stack.pop(m - 2)
                        s1, e1 = stack.pop(m - 3)
                        merge_slices(arr, s1, e1, e2, stats)
                        stack.insert(m - 3, (s1, e2))
                    else:
                        s2, e2 = stack.pop(m - 1)
                        s1, e1 = stack.pop(m - 2)
                        merge_slices(arr, s1, e1, e2, stats)
                        stack.insert(m - 2, (s1, e2))
                    continue
            B = stack[-2][1] - stack[-2][0]
            C = stack[-1][1] - stack[-1][0]
            if B <= C:
                s2, e2 = stack.pop()
                s1, e1 = stack.pop()
                merge_slices(arr, s1, e1, e2, stats)
                stack.append((s1, e2))
            else:
                break
    while len(stack) > 1:
        s2, e2 = stack.pop()
        s1, e1 = stack.pop()
        merge_slices(arr, s1, e1, e2, stats)
        stack.append((s1, e2))
    return arr, stats

def bottom_up_mergesort(data):
    arr = list(data)
    n = len(arr)
    stats = {"moves": 0, "comps": 0}
    width = 1
    while width < n:
        for l in range(0, n, 2 * width):
            m = min(l + width, n)
            r = min(l + 2 * width, n)
            if m < r:
                merge_slices(arr, l, m, r, stats)
        width *= 2
    return arr, stats

def quicksort_3way(data, seed=0):
    arr = list(data)
    rng = random.Random(seed)
    stats = {"moves": 0, "comps": 0}
    stack = [(0, len(arr) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo >= hi:
            continue
        pidx = rng.randint(lo, hi)
        arr[lo], arr[pidx] = arr[pidx], arr[lo]
        pivot = arr[lo]
        lt, i, gt = lo, lo + 1, hi
        while i <= gt:
            stats["comps"] += 1
            if arr[i] < pivot:
                arr[lt], arr[i] = arr[i], arr[lt]
                stats["moves"] += 2
                lt += 1; i += 1
            elif arr[i] > pivot:
                arr[i], arr[gt] = arr[gt], arr[i]
                stats["moves"] += 2
                gt -= 1
            else:
                i += 1
        stack.append((lo, lt - 1))
        stack.append((gt + 1, hi))
    return arr, stats

def make_skewed_runs(rng, n=6000):
    arr = []
    while len(arr) < n:
        rlen = int(min(n - len(arr), max(8, int(rng.paretovariate(1.3) * 18))))
        seg = [rng.randint(0, 100000) for _ in range(rlen)]
        seg.sort(reverse=(rng.random() < 0.25))
        arr.extend(seg)
    return arr[:n]

def make_uniform(rng, n=6000):
    return [rng.randint(0, 100000) for _ in range(n)]

def run():
    regimes = {"skewed_runs": make_skewed_runs, "uniform_random": make_uniform}
    algos = ["powersort", "timsort_policy", "bottom_up_mergesort", "quicksort_3way"]
    raw = {reg: {a: {"moves": [], "comps": [], "ms": []} for a in algos} for reg in regimes}

    for seed in SEEDS:
        for reg_name, gen in regimes.items():
            rng = random.Random(seed * 17 + (1 if reg_name == "skewed_runs" else 2))
            data = gen(rng, 6000)
            expected = sorted(data)
            for a in algos:
                t0 = time.perf_counter()
                if a == "powersort":
                    out, st = powersort(data)
                elif a == "timsort_policy":
                    out, st = timsort_policy(data)
                elif a == "bottom_up_mergesort":
                    out, st = bottom_up_mergesort(data)
                else:
                    out, st = quicksort_3way(data, seed=seed)
                dt = (time.perf_counter() - t0) * 1000.0
                assert out == expected, f"Sort mismatch for {a} seed={seed} regime={reg_name}"
                raw[reg_name][a]["moves"].append(st["moves"])
                raw[reg_name][a]["comps"].append(st["comps"])
                raw[reg_name][a]["ms"].append(dt)

    summary = {}
    for reg in regimes:
        summary[reg] = {}
        for a in algos:
            summary[reg][a] = {
                m: {"mean": statistics.mean(raw[reg][a][m]), "sd": statistics.stdev(raw[reg][a][m])}
                for m in ("moves", "comps", "ms")
            }

    tests = {
        "skewed_moves_powersort_vs_timsort": paired_t_df11(raw["skewed_runs"]["powersort"]["moves"], raw["skewed_runs"]["timsort_policy"]["moves"]),
        "skewed_moves_powersort_vs_bottomup": paired_t_df11(raw["skewed_runs"]["powersort"]["moves"], raw["skewed_runs"]["bottom_up_mergesort"]["moves"]),
        "skewed_comps_powersort_vs_quicksort": paired_t_df11(raw["skewed_runs"]["powersort"]["comps"], raw["skewed_runs"]["quicksort_3way"]["comps"]),
        "uniform_moves_powersort_vs_bottomup": paired_t_df11(raw["uniform_random"]["powersort"]["moves"], raw["uniform_random"]["bottom_up_mergesort"]["moves"]),
    }

    beats_bu_skewed = tests["skewed_moves_powersort_vs_bottomup"]["significant"] and tests["skewed_moves_powersort_vs_bottomup"]["mean_diff"] < 0
    beats_tim_skewed = tests["skewed_moves_powersort_vs_timsort"]["significant"] and tests["skewed_moves_powersort_vs_timsort"]["mean_diff"] < 0
    beats_qs_skewed = tests["skewed_comps_powersort_vs_quicksort"]["significant"] and tests["skewed_comps_powersort_vs_quicksort"]["mean_diff"] < 0
    beats_bu_uniform = tests["uniform_moves_powersort_vs_bottomup"]["significant"] and tests["uniform_moves_powersort_vs_bottomup"]["mean_diff"] < 0

    if beats_bu_skewed and beats_qs_skewed and (not beats_bu_uniform or not beats_tim_skewed):
        verdict = "有条件成立"
    elif beats_bu_skewed and beats_tim_skewed and beats_qs_skewed and beats_bu_uniform:
        verdict = "成立"
    elif beats_bu_skewed or beats_qs_skewed:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "project_id": "powersort-vs-timsort-mergesort-quicksort-lab--gem110h7--p11",
        "seeds": SEEDS,
        "n_elements": 6000,
        "hypothesis": "On skewed run-structured arrays (N=6000, 12 seeds), Powersort significantly reduces merge element moves vs Bottom-Up Mergesort and Timsort stack policy, and reduces comparisons vs 3-Way Quicksort; on uniform random data its merge-policy advantage narrows.",
        "verdict": verdict,
        "summary": summary,
        "paired_t_tests_df11": tests,
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    labels = ["Powersort", "Timsort\nPolicy", "Bottom-Up\nMergesort", "3-Way\nQuicksort"]
    colors = ["#2563eb", "#0891b2", "#64748b", "#d97706"]

    means1 = [summary["skewed_runs"][a]["moves"]["mean"] / 1000.0 for a in algos]
    sds1 = [summary["skewed_runs"][a]["moves"]["sd"] / 1000.0 for a in algos]
    bars1 = axes[0].bar(labels, means1, yerr=sds1, capsize=5, color=colors, edgecolor="#1e293b", linewidth=0.8)
    ymax1 = max(m + s for m, s in zip(means1, sds1)) * 1.28
    axes[0].set_ylim(0, ymax1)
    axes[0].set_ylabel("Copies / Swap-Moves (×1,000, lower is better)")
    axes[0].set_title("Skewed Runs (N=6,000, 12 seeds): Copies / Swap-Moves")
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)
    for b, m, s in zip(bars1, means1, sds1):
        axes[0].text(b.get_x() + b.get_width()/2, m + s + ymax1*0.025, f"{m:.1f}k", ha="center", va="bottom", fontsize=9, fontweight="bold")

    x = list(range(len(algos)))
    w = 0.36
    m_sk = [summary["skewed_runs"][a]["comps"]["mean"] / 1000.0 for a in algos]
    s_sk = [summary["skewed_runs"][a]["comps"]["sd"] / 1000.0 for a in algos]
    m_un = [summary["uniform_random"][a]["comps"]["mean"] / 1000.0 for a in algos]
    s_un = [summary["uniform_random"][a]["comps"]["sd"] / 1000.0 for a in algos]
    b_sk = axes[1].bar([i - w/2 for i in x], m_sk, width=w, yerr=s_sk, capsize=4, label="Skewed Runs", color="#2563eb", edgecolor="#1e293b", linewidth=0.7)
    b_un = axes[1].bar([i + w/2 for i in x], m_un, width=w, yerr=s_un, capsize=4, label="Uniform Random", color="#94a3b8", edgecolor="#1e293b", linewidth=0.7)
    ymax2 = max(max(m + s for m, s in zip(m_sk, s_sk)), max(m + s for m, s in zip(m_un, s_un))) * 1.30
    axes[1].set_ylim(0, ymax2)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels)
    axes[1].set_ylabel("Comparisons (×1,000, lower is better)")
    axes[1].set_title("Element Comparisons: Skewed Runs vs Uniform Random")
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)
    axes[1].legend(loc="upper left", frameon=True, fontsize=8.5)
    for b, m, s in zip(b_sk, m_sk, s_sk):
        axes[1].text(b.get_x() + b.get_width()/2, m + s + ymax2*0.02, f"{m:.1f}k", ha="center", va="bottom", fontsize=8)
    for b, m, s in zip(b_un, m_un, s_un):
        axes[1].text(b.get_x() + b.get_width()/2, m + s + ymax2*0.02, f"{m:.1f}k", ha="center", va="bottom", fontsize=8)

    fig.suptitle(f"P11 Powersort Benchmark (12 seeds, df=11) — Verdict: {VERDICT_EN.get(verdict, verdict)}", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print(f"P11 DONE: verdict={verdict} | skewed moves: ps={summary['skewed_runs']['powersort']['moves']['mean']:.0f}, tim={summary['skewed_runs']['timsort_policy']['moves']['mean']:.0f}, bu={summary['skewed_runs']['bottom_up_mergesort']['moves']['mean']:.0f} | t(ps-tim)={tests['skewed_moves_powersort_vs_timsort']['t_stat']:.2f}, t(ps-bu)={tests['skewed_moves_powersort_vs_bottomup']['t_stat']:.2f}")

if __name__ == "__main__":
    run()
