#!/usr/bin/env python3
"""12-seed Exploratory R&D: Graph Coloring Natural Greedy vs Welsh-Powell vs DSATUR (V3)."""
import argparse, gc, json, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(2421, 2433))

def permute_graph(adj, rng):
    n = len(adj)
    perm = list(range(n))
    rng.shuffle(perm)
    out = [set() for _ in range(n)]
    for u in range(n):
        pu = perm[u]
        for v in adj[u]:
            out[pu].add(perm[v])
    return out

def gen_er(n, p, rng):
    adj = [set() for _ in range(n)]
    for i in range(n):
        for j in range(i+1, n):
            if rng.random() < p:
                adj[i].add(j); adj[j].add(i)
    return adj

def gen_ba(n, m, rng):
    adj = [set() for _ in range(n)]
    for i in range(m + 1):
        for j in range(i + 1, m + 1):
            adj[i].add(j); adj[j].add(i)
    targets = list(range(m + 1)) * m
    for u in range(m + 1, n):
        chosen = set()
        while len(chosen) < m:
            chosen.add(rng.choice(targets))
        for v in chosen:
            adj[u].add(v); adj[v].add(u)
            targets.append(u); targets.append(v)
    # Randomly permute vertex IDs so Natural Greedy does not leak construction degeneracy order
    return permute_graph(adj, rng)

def gen_planted_k(n, k, p, rng):
    parts = [i % k for i in range(n)]
    rng.shuffle(parts)
    adj = [set() for _ in range(n)]
    for i in range(n):
        for j in range(i+1, n):
            if parts[i] != parts[j] and rng.random() < p:
                adj[i].add(j); adj[j].add(i)
    return adj

def verify_coloring(adj, colors):
    assert len(colors) == len(adj)
    for u, nbrs in enumerate(adj):
        assert colors[u] >= 0
        for v in nbrs:
            assert colors[u] != colors[v]

def greedy_order(adj, order):
    colors = [-1]*len(adj)
    for u in order:
        used = {colors[v] for v in adj[u] if colors[v] != -1}
        c = 0
        while c in used:
            c += 1
        colors[u] = c
    return colors

def color_natural(adj):
    return greedy_order(adj, list(range(len(adj))))

def color_welsh_powell(adj):
    order = sorted(range(len(adj)), key=lambda u: (-len(adj[u]), u))
    return greedy_order(adj, order)

def color_dsatur(adj):
    n = len(adj)
    colors = [-1]*n
    sat = [set() for _ in range(n)]
    uncolored = set(range(n))
    for _ in range(n):
        u = max(uncolored, key=lambda x: (len(sat[x]), len(adj[x]), -x))
        c = 0
        while c in sat[u]:
            c += 1
        colors[u] = c
        uncolored.remove(u)
        for v in adj[u]:
            if colors[v] == -1:
                sat[v].add(c)
    return colors

def self_test():
    rng = random.Random(7)
    adj = gen_planted_k(24, 4, 0.5, rng)
    for fn in (color_natural, color_welsh_powell, color_dsatur):
        cols = fn(adj)
        verify_coloring(adj, cols)
    print("[PASS] P12 Graph Coloring V3 self-test passed")

def run_experiment():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    n = 60
    # Warmup
    _ = color_dsatur(gen_er(30, 0.25, random.Random(1)))

    regimes = {
        "ER(60,0.25)": lambda rng: gen_er(n, 0.25, rng),
        "BA(60,m=4)": lambda rng: gen_ba(n, 4, rng),
        "Planted-4(60)": lambda rng: gen_planted_k(n, 4, 0.45, rng),
    }
    algos = [("Greedy", color_natural), ("Welsh-Powell", color_welsh_powell), ("DSATUR", color_dsatur)]
    summary = {}
    for rname, gen_fn in regimes.items():
        res = {a: {"colors": [], "ms": []} for a, _ in algos}
        for s in SEEDS:
            adj = gen_fn(random.Random(s))
            for aname, fn in algos:
                gc.collect()
                t0 = time.perf_counter()
                cols = fn(adj)
                dt = (time.perf_counter() - t0) * 1000
                verify_coloring(adj, cols)
                res[aname]["colors"].append(max(cols) + 1)
                res[aname]["ms"].append(dt)
        summary[rname] = {
            a: {
                "mean_colors": round(statistics.mean(v["colors"]), 3),
                "std_colors": round(statistics.stdev(v["colors"]), 3),
                "mean_ms": round(statistics.mean(v["ms"]), 4),
                "std_ms": round(statistics.stdev(v["ms"]), 4),
            } for a, v in res.items()
        }

    all_better = all(
        summary[r]["DSATUR"]["mean_colors"] < summary[r]["Greedy"]["mean_colors"]
        and summary[r]["DSATUR"]["mean_colors"] < summary[r]["Welsh-Powell"]["mean_colors"]
        for r in regimes
    )
    planted_ok = summary["Planted-4(60)"]["DSATUR"]["mean_colors"] <= 4.25
    if all_better and planted_ok:
        verdict_zh, verdict_en = "成立", "Supported"
    elif all_better or planted_ok:
        verdict_zh, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict_zh, verdict_en = "已否证", "Refuted"

    payload = {
        "experiment": "Graph Coloring: Natural Greedy vs Welsh-Powell vs DSATUR (n=60, 12 seeds, permuted BA)",
        "seeds": SEEDS,
        "hypothesis": "DSATUR achieves strictly lower mean chromatic count than both Natural Greedy and Welsh-Powell across ER, permuted BA, and Planted-4 graphs, and averages <= 4.25 colors on Planted-4(60).",
        "failure_criteria": "If DSATUR fails to beat either baseline in any family or exceeds 4.25 mean colors on Planted-4, downgrade verdict.",
        "summary": summary,
        "official_verdict": verdict_zh,
        "verdict_en": verdict_en,
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8))
    rnames = list(regimes.keys())
    x = list(range(len(rnames))); w = 0.25
    colors_bar = ["#64748b", "#38bdf8", "#a855f7"]
    for idx, (aname, _) in enumerate(algos):
        means = [summary[r][aname]["mean_colors"] for r in rnames]
        stds = [summary[r][aname]["std_colors"] for r in rnames]
        axes[0].bar([xi + (idx-1)*w for xi in x], means, width=w, yerr=stds, capsize=4, label=aname, color=colors_bar[idx])
    axes[0].set_xticks(x); axes[0].set_xticklabels(rnames)
    axes[0].set_ylabel("Colors Used (Mean +/- 1 SD)")
    axes[0].set_title("Chromatic Count Across 12 Seeds")
    axes[0].set_ylim(0, 12.2)
    axes[0].legend(loc="upper center", ncol=3); axes[0].grid(axis="y", alpha=0.3)

    max_ms = max(summary[r][a]["mean_ms"] + summary[r][a]["std_ms"] for r in rnames for a, _ in algos)
    for idx, (aname, _) in enumerate(algos):
        means = [summary[r][aname]["mean_ms"] for r in rnames]
        stds = [summary[r][aname]["std_ms"] for r in rnames]
        axes[1].bar([xi + (idx-1)*w for xi in x], means, width=w, yerr=stds, capsize=4, label=aname, color=colors_bar[idx])
    axes[1].set_xticks(x); axes[1].set_xticklabels(rnames)
    axes[1].set_ylabel("Runtime (ms, Mean +/- 1 SD)")
    axes[1].set_title("Coloring Runtime Overhead")
    axes[1].set_ylim(0, max_ms * 1.28)
    axes[1].legend(loc="upper center", ncol=3); axes[1].grid(axis="y", alpha=0.3)

    fig.suptitle(f"Graph Coloring (n=60, 12 Seeds): Greedy vs Welsh-Powell vs DSATUR — Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print(f"[DONE] P12 V3 verdict={verdict_zh} ({verdict_en}) | BA Greedy={summary['BA(60,m=4)']['Greedy']['mean_colors']} WP={summary['BA(60,m=4)']['Welsh-Powell']['mean_colors']} DSATUR={summary['BA(60,m=4)']['DSATUR']['mean_colors']} | Planted-4 DSATUR={summary['Planted-4(60)']['DSATUR']['mean_colors']}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        self_test(); run_experiment()
