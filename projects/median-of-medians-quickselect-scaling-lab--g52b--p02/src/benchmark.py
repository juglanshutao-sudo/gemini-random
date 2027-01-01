import csv, gc, json, pathlib, platform, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter
from src.select_algos import select_sort, select_quickselect_last, select_quickselect_med3, select_bfprt

ROOT = pathlib.Path(__file__).resolve().parent.parent


def gen_random(n: int, seed: int):
    rng = random.Random(seed)
    return [rng.random() for _ in range(n)]


def gen_sorted_adversarial(n: int, seed: int):
    return [float(i + (seed % 7) * 0.01) for i in range(n)]


def gen_many_dups(n: int, seed: int):
    rng = random.Random(seed)
    return [float(rng.randint(0, 7)) for _ in range(n)]


def run():
    regimes = [
        ("uniform_random", "Uniform Random", gen_random),
        ("sorted_adv", "Sorted (Last-Pivot Adversarial)", gen_sorted_adversarial),
        ("many_duplicates", "8-Value High-Duplicate", gen_many_dups),
    ]
    sizes = [200, 500, 1000, 2000]
    algos = [
        ("sort_timsort", "Timsort + Index (C, runtime only)", select_sort),
        ("qselect_last", "Quickselect (Last Pivot, 3-way)", select_quickselect_last),
        ("qselect_med3", "Quickselect (Median-of-3, 3-way)", select_quickselect_med3),
        ("bfprt_mom", "BFPRT Median-of-Medians O(N)", select_bfprt),
    ]
    rows = []
    gc.disable()
    try:
        for rkey, _, gen in regimes:
            for n in sizes:
                insts = [gen(n, 5202 + n + k) for k in range(3)]
                k_mid = n // 2
                ref_vals = [select_sort(arr, k_mid)[0] for arr in insts]
                for akey, _, fn in algos:
                    t_w0 = time.perf_counter()
                    fn(insts[0], k_mid)
                    t_single = max(1e-6, time.perf_counter() - t_w0)
                    batch = max(1, min(30, int(0.006 / t_single)))
                    times, comps_l = [], []
                    for arr, ref_v in zip(insts, ref_vals):
                        for _ in range(4):
                            t0 = time.perf_counter()
                            for _ in range(batch):
                                val, c = fn(arr, k_mid)
                            times.append(((time.perf_counter() - t0) * 1000.0) / batch)
                            assert val == ref_v, f"Selection mismatch in {akey}: {val} != {ref_v}"
                            if c is not None:
                                comps_l.append(c)
                    q = statistics.quantiles(times, n=4)
                    rows.append({
                        "regime": rkey, "n": n, "algorithm": akey,
                        "median_ms": round(statistics.median(times), 4),
                        "p25_ms": round(q[0], 4), "p75_ms": round(q[2], 4),
                        "comps_per_n": round(statistics.median(comps_l) / n, 3) if comps_l else "",
                    })
    finally:
        gc.enable()
    with open(ROOT / "data" / "benchmark_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (ROOT / "data" / "benchmark_summary.json").write_text(json.dumps({
        "meta": {"sizes": sizes, "n_inst": 3, "n_rep": 4, "python": platform.python_version()},
        "rows": rows,
    }, indent=2))

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 6.9), sharex=True)
    styles = {
        "sort_timsort": ("#7f7f7f", "--", "s"),
        "qselect_last": ("#d62728", "-.", "x"),
        "qselect_med3": ("#1f77b4", "-", "o"),
        "bfprt_mom": ("#2ca02c", ":", "D"),
    }
    for ci, (rkey, rtitle, _) in enumerate(regimes):
        ax_t, ax_c = axes[0, ci], axes[1, ci]
        for akey, alabel, _ in algos:
            sub = [r for r in rows if r["regime"] == rkey and r["algorithm"] == akey]
            xs = [r["n"] for r in sub]
            ym = [r["median_ms"] for r in sub]
            y25, y75 = [r["p25_ms"] for r in sub], [r["p75_ms"] for r in sub]
            c, ls, mk = styles[akey]
            ax_t.plot(xs, ym, color=c, ls=ls, marker=mk, lw=1.9, label=alabel)
            ax_t.fill_between(xs, y25, y75, color=c, alpha=0.14)
            if akey != "sort_timsort":
                yc = [float(r["comps_per_n"]) for r in sub]
                ax_c.plot(xs, yc, color=c, ls=ls, marker=mk, lw=1.9)
        ax_t.set_yscale("log")
        if rkey == "sorted_adv":
            ax_c.set_yscale("log")
        else:
            ax_c.yaxis.set_major_formatter(ScalarFormatter())
        ax_t.set_title(rtitle, fontsize=10.5, fontweight="bold")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_c.grid(True, which="both", alpha=0.25)
        ax_c.set_xticks(sizes)
        ax_c.set_xlabel("Array Length N")
        if ci == 0:
            ax_t.set_ylabel("Selection Time (ms, median & IQR)")
            ax_c.set_ylabel("Exact Comparisons / N (Timsort N/A)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.94))
    fig.suptitle("Order-Statistics Selection: Timsort vs Last-Pivot / Med3 Quickselect vs BFPRT O(N) (3 inst x 4 rep, batched)", fontsize=12, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(ROOT / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    print(f"P02 V2 Selection benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
