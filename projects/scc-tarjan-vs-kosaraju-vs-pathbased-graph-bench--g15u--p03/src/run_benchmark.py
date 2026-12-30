"""Run P03 V2 SCC benchmark: 6 sizes (df=4) up to V=12800, true DAG chain, clean visual separation."""
from __future__ import annotations
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import json
import random
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from scc_algos import (
    build_directed_adj,
    tarjan_scc_adj,
    kosaraju_scc_adj,
    gabow_scc_adj,
    canonical_partition,
    verify_condensation_dag,
)


def gen_er_critical(n: int, seed: int):
    rng = random.Random(seed)
    m = int(2.2 * n)
    seen = set()
    edges = []
    for _ in range(m):
        u = rng.randrange(n)
        v = rng.randrange(n)
        if u != v and (u, v) not in seen:
            seen.add((u, v))
            edges.append((u, v))
    return edges


def gen_dag_of_cliques(n: int, seed: int):
    rng = random.Random(seed)
    edges = []
    blk = 20
    num_blk = max(1, n // blk)
    for b in range(num_blk):
        start = b * blk
        end = min(n, start + blk)
        for u in range(start, end):
            edges.append((u, start + ((u - start + 1) % (end - start))))
            for _ in range(2):
                v = rng.randrange(start, end)
                if v != u:
                    edges.append((u, v))
        if b + 1 < num_blk:
            next_start = (b + 1) * blk
            for _ in range(8):
                edges.append((rng.randrange(start, end), rng.randrange(next_start, min(n, next_start + blk))))
    return list(set(edges))


def gen_long_scc_chain(n: int, seed: int):
    """True deep chain of small 4-node SCCs connected into a long condensation DAG (depth n/4)."""
    rng = random.Random(seed)
    edges = []
    blk = 4
    num_blk = max(1, n // blk)
    for b in range(num_blk):
        s = b * blk
        e = min(n, s + blk)
        for u in range(s, e):
            edges.append((u, s + ((u - s + 1) % (e - s))))
        if b + 1 < num_blk:
            edges.append((e - 1, (b + 1) * blk))
            if b + 2 < num_blk and rng.random() < 0.25:
                edges.append((s, (b + 2) * blk))
    return list(set(edges))


def fit_slope_se(xs, ys):
    lx = np.log(np.asarray(xs, dtype=float))
    ly = np.log(np.asarray(ys, dtype=float))
    slope, intercept = np.polyfit(lx, ly, 1)
    pred = slope * lx + intercept
    ss_res = float(np.sum((ly - pred) ** 2))
    ss_tot = float(np.sum((ly - np.mean(ly)) ** 2))
    df = max(1, len(lx) - 2)
    se = float(np.sqrt(ss_res / (df * np.sum((lx - np.mean(lx)) ** 2))))
    r2 = 1.0 - ss_res / max(ss_tot, 1e-12)
    return round(float(slope), 4), round(se, 4), round(r2, 4), df


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    topologies = [
        ("er_critical", "ER Critical (E≈2.2V)", gen_er_critical, [400, 800, 1600, 3200, 6400, 12800]),
        ("dag_of_cliques", "DAG of 20-Node Cliques", gen_dag_of_cliques, [400, 800, 1600, 3200, 6400, 12800]),
        ("long_scc_chain", "Deep Chain of 4-Node SCCs", gen_long_scc_chain, [400, 800, 1600, 3200, 6400, 12800]),
    ]
    algos = [
        ("Tarjan (Iter)", tarjan_scc_adj),
        ("Kosaraju (Iter)", kosaraju_scc_adj),
        ("Gabow Path-Based", gabow_scc_adj),
    ]
    seeds = [11, 22, 33, 44, 55]
    repeats = 5

    # Warm-up
    w_adj = build_directed_adj(400, gen_er_critical(400, 1))
    for _, fn in algos:
        fn(400, w_adj)

    summary = {
        "metadata": {
            "seeds": seeds,
            "repeats": repeats,
            "omp_threads": os.environ.get("OMP_NUM_THREADS", "1"),
            "timed_scope": "solve_only_excluding_graph_build",
            "ci_note": "df=4 (6 sizes); use t_{0.975,4}=2.776 * SE for 95% CI",
        },
        "topologies": {},
    }

    for tkey, tlabel, gen_fn, sizes in topologies:
        topo_data = {a[0]: [] for a in algos}
        for n in sizes:
            per_algo = {a[0]: [] for a in algos}
            e_counts = []
            scc_counts = []
            for s in seeds:
                edges = gen_fn(n, s)
                e_counts.append(len(edges))
                adj = build_directed_adj(n, edges)
                order = list(algos)
                random.Random(s + n).shuffle(order)
                parts = []
                for aname, afn in order:
                    times = []
                    out = None
                    for _ in range(repeats):
                        t0 = time.perf_counter()
                        out = afn(n, adj)
                        times.append((time.perf_counter() - t0) * 1000.0)
                    per_algo[aname].append(float(np.median(times)))
                    assert verify_condensation_dag(n, adj, out), f"Invalid SCC on {tkey} n={n}"
                    parts.append(canonical_partition(out))
                    scc_counts.append(len(out))
                assert parts[0] == parts[1] == parts[2], "SCC mismatch across algorithms"
            for aname, _ in algos:
                arr = np.array(per_algo[aname])
                topo_data[aname].append({
                    "v": n,
                    "e_mean": int(round(float(np.mean(e_counts)))),
                    "scc_mean": int(round(float(np.mean(scc_counts)))),
                    "ms_median": round(float(np.median(arr)), 4),
                    "ms_p25": round(float(np.percentile(arr, 25)), 4),
                    "ms_p75": round(float(np.percentile(arr, 75)), 4),
                })
        slopes = {}
        for aname, _ in algos:
            xs = [r["v"] for r in topo_data[aname]]
            ys = [r["ms_median"] for r in topo_data[aname]]
            sl, se, r2, df = fit_slope_se(xs, ys)
            slopes[aname] = {"alpha": sl, "se": se, "r2": r2, "df": df}
        summary["topologies"][tkey] = {"series": topo_data, "slopes": slopes}

    (out_dir / "scc_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # 3-panel V2 chart with unified y-axis, dashed Gabow separation, and explicit IQR legend
    colors = {"Tarjan (Iter)": "#1f7a5c", "Kosaraju (Iter)": "#c0392b", "Gabow Path-Based": "#2980b9"}
    styles = {"Tarjan (Iter)": ("o", "-"), "Kosaraju (Iter)": ("s", "-"), "Gabow Path-Based": ("^", "--")}
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.9), dpi=160, sharey=True)
    for ax, (tkey, tlabel, _, _) in zip(axes, topologies):
        td = summary["topologies"][tkey]
        for aname, _ in algos:
            rows = td["series"][aname]
            vs = [r["v"] for r in rows]
            med = [r["ms_median"] for r in rows]
            p25 = [r["ms_p25"] for r in rows]
            p75 = [r["ms_p75"] for r in rows]
            sl = td["slopes"][aname]
            mk, ls = styles[aname]
            ax.plot(vs, med, marker=mk, linestyle=ls, color=colors[aname], lw=2.1, ms=6.0,
                    label=f"{aname} (α={sl['alpha']:.2f}±{sl['se']:.2f})")
            ax.fill_between(vs, p25, p75, color=colors[aname], alpha=0.13)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(tlabel, fontsize=11, fontweight="bold")
        ax.set_xlabel("Vertices $|V|$ (log)")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(fontsize=8, loc="upper left")
    axes[0].set_ylabel("Solve Time (ms, log; Median & IQR)")
    fig.suptitle("Iterative SCC Scaling V2 (|V|∈[400, 12800], df=4, Shaded Bands = IQR)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "scc_benchmark.png")
    plt.close(fig)
    print("P03 V2 benchmark complete.")


if __name__ == "__main__":
    main()
