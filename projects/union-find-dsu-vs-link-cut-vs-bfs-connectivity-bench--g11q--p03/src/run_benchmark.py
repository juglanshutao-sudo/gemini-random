"""Benchmark Quick-Find, DSU, Link-Cut Tree, and Dynamic BFS across incremental and fully-dynamic workloads."""
import json
import pathlib
import random
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from connectivity import QuickFind, DSU, DynamicBFS, LinkCutTree


def bench_incremental(n, n_ops, seed=0):
    rng = random.Random(seed)
    ops = []
    # Mix of 40% unions and 60% connectivity queries
    for _ in range(n_ops):
        u = rng.randrange(n)
        v = rng.randrange(n)
        kind = "U" if rng.random() < 0.4 else "Q"
        ops.append((kind, u, v))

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
        results[name] = {"ms": dt, "ops": ds.ops, "checksum": ans}
    return results


def bench_dynamic_forest(n, n_ops, seed=0):
    """Fully dynamic forest workload: link, cut, and connected queries."""
    rng = random.Random(seed)
    lct = LinkCutTree(n)
    bfs = DynamicBFS(n)
    edges = []
    workload = []

    # Generate valid forest operations using LCT as oracle for tree validity
    oracle = LinkCutTree(n)
    for _ in range(n_ops):
        r = rng.random()
        if r < 0.35 or len(edges) < n // 4:
            u = rng.randrange(n)
            v = rng.randrange(n)
            if u != v and not oracle.connected(u, v):
                oracle.link(u, v)
                edges.append((u, v))
                workload.append(("L", u, v))
            else:
                workload.append(("Q", u, v))
        elif r < 0.60 and edges:
            idx = rng.randrange(len(edges))
            u, v = edges.pop(idx)
            oracle.cut(u, v)
            workload.append(("C", u, v))
        else:
            u = rng.randrange(n)
            v = rng.randrange(n)
            workload.append(("Q", u, v))

    out = {}
    for name, ds in [("LinkCut", lct), ("BFS", bfs)]:
        t0 = time.perf_counter()
        ans = 0
        for kind, u, v in workload:
            if kind == "L":
                ds.link(u, v)
            elif kind == "C":
                ds.cut(u, v)
            else:
                ans += int(ds.connected(u, v))
        dt = (time.perf_counter() - t0) * 1e3
        out[name] = {"ms": dt, "ops": ds.ops, "checksum": ans}
    assert out["LinkCut"]["checksum"] == out["BFS"]["checksum"]
    return out


def main():
    out_dir = pathlib.Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    ns = [100, 250, 500, 1000, 2000]
    inc_data = []
    dyn_data = []
    for n in ns:
        inc_runs = [bench_incremental(n, n * 3, seed=10 + s) for s in range(3)]
        row_inc = {"n": n}
        for name in ["QuickFind", "DSU", "LinkCut", "BFS"]:
            row_inc[f"{name}_ms"] = float(np.median([r[name]["ms"] for r in inc_runs]))
            row_inc[f"{name}_ops_per_q"] = float(np.mean([r[name]["ops"] / (n * 3) for r in inc_runs]))
        inc_data.append(row_inc)

        dyn_runs = [bench_dynamic_forest(n, n * 3, seed=20 + s) for s in range(3)]
        row_dyn = {"n": n}
        for name in ["LinkCut", "BFS"]:
            row_dyn[f"{name}_ms"] = float(np.median([r[name]["ms"] for r in dyn_runs]))
            row_dyn[f"{name}_ops_per_q"] = float(np.mean([r[name]["ops"] / (n * 3) for r in dyn_runs]))
        dyn_data.append(row_dyn)

    metrics = {"incremental": inc_data, "dynamic_forest": dyn_data}
    (out_dir / "connectivity_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)
    styles = {
        "QuickFind": ("o-", "#d62728"),
        "DSU": ("s-", "#2ca02c"),
        "LinkCut": ("D-", "#1f77b4"),
        "BFS": ("^--", "#ff7f0e"),
    }

    ax = axes[0]
    for name, (fmt, col) in styles.items():
        ax.plot([r["n"] for r in inc_data], [r[f"{name}_ms"] for r in inc_data], fmt, color=col, lw=2, label=name)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Vertices N (3N Mixed Ops)")
    ax.set_ylabel("Median Wall Time (ms, log)")
    ax.set_title("Incremental Connectivity Runtime")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5, loc="upper left")

    ax = axes[1]
    for name, (fmt, col) in styles.items():
        ax.plot([r["n"] for r in inc_data], [r[f"{name}_ops_per_q"] for r in inc_data], fmt, color=col, lw=2, label=name)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Vertices N")
    ax.set_ylabel("Internal Work per Operation (log)")
    ax.set_title("Incremental Work Complexity")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5, loc="upper left")

    ax = axes[2]
    for name in ["LinkCut", "BFS"]:
        fmt, col = styles[name]
        ax.plot([r["n"] for r in dyn_data], [r[f"{name}_ms"] for r in dyn_data], fmt, color=col, lw=2, label=name)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Vertices N (3N Link/Cut/Query Ops)")
    ax.set_ylabel("Median Wall Time (ms, log)")
    ax.set_title("Fully Dynamic Forest (Insert + Delete)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5, loc="upper left")

    fig.suptitle("Dynamic Graph Connectivity Lab: Quick-Find vs DSU vs Link-Cut Tree vs BFS", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "connectivity_benchmark.png")
    plt.close(fig)
    print("P03 benchmark complete: N=2000 inc=", inc_data[-1], "dyn=", dyn_data[-1])


if __name__ == "__main__":
    main()
