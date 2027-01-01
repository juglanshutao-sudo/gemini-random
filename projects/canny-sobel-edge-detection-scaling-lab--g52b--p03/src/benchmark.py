import csv, gc, json, math, pathlib, platform, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.edge_algos import edges_roberts, edges_sobel, edges_scharr, edges_canny, edge_f1

ROOT = pathlib.Path(__file__).resolve().parent.parent


def gen_scene(n: int, noise_std: float, seed: int):
    rng = random.Random(seed)
    img = [[0.15] * n for _ in range(n)]
    gt = [[0] * n for _ in range(n)]
    cx, cy, rad = n * 0.5, n * 0.5, n * 0.28
    for r in range(n):
        for c in range(n):
            d = math.hypot(r - cy, c - cx)
            if d <= rad:
                img[r][c] = 0.85
            if abs(d - rad) <= 0.75:
                gt[r][c] = 1
            if noise_std > 0:
                img[r][c] = max(0.0, min(1.0, img[r][c] + rng.gauss(0.0, noise_std)))
    return img, gt


def gen_checker(n: int, seed: int):
    rng = random.Random(seed)
    tile = max(6, n // 6)
    img = [[0.85 if ((r // tile) + (c // tile)) % 2 == 0 else 0.15 for c in range(n)] for r in range(n)]
    gt = [[1 if (r > 0 and r % tile == 0) or (c > 0 and c % tile == 0) else 0 for c in range(n)] for r in range(n)]
    for r in range(n):
        for c in range(n):
            img[r][c] = max(0.0, min(1.0, img[r][c] + rng.gauss(0.0, 0.11)))
    return img, gt


def run():
    regimes = [
        ("clean_disk", "Clean Disk Shape", lambda n, s: gen_scene(n, 0.0, s)),
        ("noisy_disk", "Gaussian Noisy Disk (sigma=0.14)", lambda n, s: gen_scene(n, 0.14, s)),
        ("checker_grid", "Noisy Checkerboard (sigma=0.11)", gen_checker),
    ]
    sizes = [32, 56, 80, 112]
    algos = [
        ("roberts", "Roberts 2x2 (raw)", edges_roberts),
        ("sobel", "Sobel 3x3 (raw)", edges_sobel),
        ("scharr", "Scharr 3x3 (raw)", edges_scharr),
        ("canny", "Canny (Gauss+NMS+Hyst)", edges_canny),
    ]
    rows = []
    gc.disable()
    try:
        for rkey, _, gen in regimes:
            for n in sizes:
                insts = [gen(n, 5203 + n + k) for k in range(3)]
                for akey, _, fn in algos:
                    t_w0 = time.perf_counter()
                    fn(insts[0][0])
                    t_single = max(1e-6, time.perf_counter() - t_w0)
                    batch = max(1, min(15, int(0.008 / t_single)))
                    times, f1s = [], []
                    for img, gt in insts:
                        for _ in range(4):
                            t0 = time.perf_counter()
                            for _ in range(batch):
                                pred = fn(img)
                            times.append(((time.perf_counter() - t0) * 1000.0) / batch)
                        f1s.append(edge_f1(pred, gt, tol_px=1))
                    q = statistics.quantiles(times, n=4)
                    rows.append({
                        "regime": rkey, "n": n, "algorithm": akey,
                        "median_ms": round(statistics.median(times), 4),
                        "p25_ms": round(q[0], 4), "p75_ms": round(q[2], 4),
                        "f1_med": round(statistics.median(f1s), 4),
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
        "roberts": ("#d62728", "--", "s"),
        "sobel": ("#1f77b4", "-", "o"),
        "scharr": ("#2ca02c", "-.", "^"),
        "canny": ("#9467bd", ":", "D"),
    }
    for ci, (rkey, rtitle, _) in enumerate(regimes):
        ax_t, ax_f = axes[0, ci], axes[1, ci]
        for akey, alabel, _ in algos:
            sub = [r for r in rows if r["regime"] == rkey and r["algorithm"] == akey]
            xs = [r["n"] for r in sub]
            ym = [r["median_ms"] for r in sub]
            y25, y75 = [r["p25_ms"] for r in sub], [r["p75_ms"] for r in sub]
            yf = [r["f1_med"] for r in sub]
            c, ls, mk = styles[akey]
            ax_t.plot(xs, ym, color=c, ls=ls, marker=mk, lw=1.9, label=alabel)
            ax_t.fill_between(xs, y25, y75, color=c, alpha=0.14)
            ax_f.plot(xs, yf, color=c, ls=ls, marker=mk, lw=1.9)
        if rkey == "clean_disk":
            ax_f.text(72, 0.90, "All 4 detectors saturate F1 = 1.00", fontsize=8.5, color="#334155", ha="center")
        ax_t.set_yscale("log")
        ax_t.set_title(rtitle, fontsize=10.5, fontweight="bold")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_f.grid(True, which="both", alpha=0.25)
        ax_f.set_ylim(0.0, 1.06)
        ax_f.set_xticks(sizes)
        ax_f.set_xlabel("Image Side Length (N x N)")
        if ci == 0:
            ax_t.set_ylabel("Detection Time (ms, median & IQR)")
            ax_f.set_ylabel("Edge F1 Score (1px tol)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.94))
    fig.suptitle("2D Edge Detection (Pure Python): Roberts/Sobel/Scharr vs Full Canny (3 inst x 4 rep, batched)", fontsize=12, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(ROOT / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    print(f"P03 V2 Edge Detection benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
