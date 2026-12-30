"""V2 Benchmark: Quick-Find vs DSU vs Link-Cut Tree vs BFS (Incremental + Spanning-Path Dynamic Forest)."""
import json
import pathlib
import random
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from connectivity import QuickFind, DSU, DynamicBFS, LinkCutTree


def _iqr(vals):
    a = np.asarray(vals, dtype=np.float64)
    return {"median": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}


def bench_incremental(n, n_ops, seed=0):
    rng = random.Random(seed)
    ops = [("U" if rng.random() < 0.4 else "Q", rng.randrange(n), rng.randrange(n)) for _ in range(n_ops)]
    results = {}
    for name, factory in [
        ("QuickFind", lambda: QuickFind(n)),
        ("DSU", lambda: DSU(n)),
        ("LinkCut", lambda: LinkCutTree(n)),
        ("BFS", lambda: DynamicBFS(n)),
    ]:
        ds = factory()
        t0 = time.perf_counter()
        ans = 0
        for kind, u, v in ops:
            if kind == "U":
                if hasattr(ds, "union"):
                    ds.union(u, v)
                else:
                    ds.link(u, v)
            else:
                ans += int(ds.connected(u, v))
        dt = (time.perf_counter() - t0) * 1e3
        results[name] = {"ms": dt, "ops_per_q": ds.ops / n_ops, "checksum": ans}
    return results


def bench_dynamic_spanning_path(n, n_rounds, seed=0):
    """High-diameter dynamic forest: N-vertex path with repeated middle cuts, endpoint queries, and relinks.

    Forces Theta(N) traversal per query in BFS vs O(log N) amortized in Link-Cut Tree.
    """
    rng = random.Random(seed)
    # Build workload: initial path 0-1-2-...-(n-1), then n_rounds of (cut mid, query ends, relink mid, query ends)
    cuts = [rng.randrange(n // 4, (3 * n) // 4) for _ in range(n_rounds)]
    out = {}
    for name, factory in [("LinkCut", lambda: LinkCutTree(n)), ("BFS", lambda: DynamicBFS(n))]:
        ds = factory()
        for i in range(n - 1):
            ds.link(i, i + 1)
        ds.ops = 0
        t0 = time.perf_counter()
        ans = 0
        for c in cuts:
            ds.cut(c, c + 1)
            ans += int(ds.connected(0, n - 1))  # False (BFS traverses half the path!)
            ds.link(c, c + 1)
            ans += int(ds.connected(0, n - 1))  # True (BFS traverses full path!)
        dt = (time.perf_counter() - t0) * 1e3
        out[name] = {"ms": dt, "ops_per_q": ds.ops / (4 * n_rounds), "checksum": ans}
    assert out["LinkCut"]["checksum"] == out["BFS"]["checksum"]
    return out


def main():
    out_dir = pathlib.Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Warmup
    bench_incremental(100, 300, seed=99)
    bench_dynamic_spanning_path(100, 20, seed=99)

    ns = [100, 250, 500, 1000, 2000]
    n_seeds = 7
    inc_data, dyn_data = [], []

    for n in ns:
        inc_runs = [bench_incremental(n, n * 3, seed=10 + s) for s in range(n_seeds)]
        row_inc = {"n": n}
        for name in ["QuickFind", "DSU", "LinkCut", "BFS"]:
            row_inc[f"{name}_ms"] = _iqr([r[name]["ms"] for r in inc_runs])
            row_inc[f"{name}_ops"] = _iqr([r[name]["ops_per_q"] for r in inc_runs])
        inc_data.append(row_inc)

        dyn_runs = [bench_dynamic_spanning_path(n, 60, seed=20 + s) for s in range(n_seeds)]
        row_dyn = {"n": n}
        for name in ["LinkCut", "BFS"]:
            row_dyn[f"{name}_ms"] = _iqr([r[name]["ms"] for r in dyn_runs])
            row_dyn[f"{name}_ops"] = _iqr([r[name]["ops_per_q"] for r in dyn_runs])
        dyn_data.append(row_dyn)

    metrics = {"incremental": inc_data, "dynamic_spanning_path": dyn_data}
    (out_dir / "connectivity_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.1), dpi=160)
    styles = {
        "QuickFind": ("o-", "#d62728"),
        "DSU": ("s-", "#2ca02c"),
        "LinkCut": ("D-", "#1f77b4"),
        "BFS": ("^--", "#ff7f0e"),
    }

    for panel_idx, (metric_key, ylabel, title) in enumerate([
        ("ms", "Wall Time (ms, median & IQR, log)", "Incremental Runtime (3N Mixed Ops)"),
        ("ops", "Internal Work / Op (median & IQR, log)", "Incremental Work Complexity"),
    ]):
        ax = axes[panel_idx]
        for name, (fmt, col) in styles.items():
            med = [r[f"{name}_{metric_key}"]["median"] for r in inc_data]
            p25 = [r[f"{name}_{metric_key}"]["p25"] for r in inc_data]
            p75 = [r[f"{name}_{metric_key}"]["p75"] for r in inc_data]
            ax.plot(ns, med, fmt, color=col, lw=2, label=name)
            ax.fill_between(ns, p25, p75, color=col, alpha=0.14)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(ns)
        ax.set_xticklabels([str(x) for x in ns])
        ax.set_xlabel("Vertices N")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.grid(True, alpha=0.3)

    ax = axes[2]
    for name in ["LinkCut", "BFS"]:
        fmt, col = styles[name]
        med = [r[f"{name}_ms"]["median"] for r in dyn_data]
        p25 = [r[f"{name}_ms"]["p25"] for r in dyn_data]
        p75 = [r[f"{name}_ms"]["p75"] for r in dyn_data]
        ax.plot(ns, med, fmt, color=col, lw=2, label=name)
        ax.fill_between(ns, p25, p75, color=col, alpha=0.14)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_xticklabels([str(x) for x in ns])
    ax.set_xlabel("Path Length N (60 Cut/Query/Link Rounds)")
    ax.set_ylabel("Wall Time (ms, median & IQR, log)")
    ax.set_title("Dynamic Spanning Path (Insert + Delete)")
    ax.grid(True, alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.93), ncol=4, fontsize=9, frameon=True)
    fig.suptitle("Dynamic Graph Connectivity Lab (V2): Quick-Find vs DSU vs Link-Cut Tree vs BFS (7 Seeds, Pure Python)", fontsize=12, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    fig.savefig(out_dir / "connectivity_benchmark.png")
    plt.close(fig)
    print("P03 V2 complete: N=2000 dyn LinkCut=", round(dyn_data[-1]["LinkCut_ms"]["median"], 2), "ms vs BFS=", round(dyn_data[-1]["BFS_ms"]["median"], 2), "ms")


if __name__ == "__main__":
    main()
