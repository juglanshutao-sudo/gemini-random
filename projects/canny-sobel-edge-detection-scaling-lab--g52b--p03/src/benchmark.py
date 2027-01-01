import csv, json, math, pathlib, random, statistics, time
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
            img[r][c] = max(0.0, min(1.0, img[r][c] + rng.gauss(0.0, 0.04)))
    return img, gt


def run():
    regimes = [
        ("clean_disk", "Clean Disk Shape", lambda n, s: gen_scene(n, 0.0, s)),
        ("noisy_disk", "Gaussian Noisy Disk (sigma=0.14)", lambda n, s: gen_scene(n, 0.14, s)),
        ("checker_grid", "Noisy Checkerboard Grid", gen_checker),
    ]
    sizes = [32, 56, 80, 112]
    algos = [
        ("roberts", "Roberts Cross 2x2", edges_roberts),
        ("sobel", "Sobel 3x3", edges_sobel),
        ("scharr", "Scharr 3x3", edges_scharr),
        ("canny", "Canny (Gauss+NMS+Hyst)", edges_canny),
    ]
    rows = []
    for rkey, _, gen in regimes:
        for n in sizes:
            insts = [gen(n, 5203 + n + k) for k in range(3)]
            for akey, _, fn in algos:
                fn(insts[0][0])
                times, f1s = [], []
                for img, gt in insts:
                    for _ in range(3):
                        t0 = time.perf_counter()
                        pred = fn(img)
                        times.append((time.perf_counter() - t0) * 1000.0)
                    f1s.append(edge_f1(pred, gt, tol_px=1))
                q = statistics.quantiles(times, n=4)
                rows.append({
                    "regime": rkey, "n": n, "algorithm": akey,
                    "median_ms": round(statistics.median(times), 4),
                    "p25_ms": round(q[0], 4), "p75_ms": round(q[2], 4),
                    "f1_med": round(statistics.median(f1s), 4),
                })
    with open(ROOT / "data" / "benchmark_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (ROOT / "data" / "benchmark_summary.json").write_text(json.dumps({"rows": rows}, indent=2))

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 6.8), sharex=True)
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
        ax_t.set_yscale("log")
        ax_t.set_title(rtitle, fontsize=10.5, fontweight="bold")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_f.grid(True, which="both", alpha=0.25)
        ax_f.set_ylim(0.0, 1.05)
        ax_f.set_xticks(sizes)
        ax_f.set_xlabel("Image Side Length (N x N)")
        if ci == 0:
            ax_t.set_ylabel("Detection Time (ms, median & IQR)")
            ax_f.set_ylabel("Edge F1 Score (1px tol)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.94))
    fig.suptitle("2D Edge Detection (Pure Python): Roberts vs Sobel vs Scharr vs Full Canny (3 inst x 3 rep)", fontsize=12, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(ROOT / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    print(f"P03 V1 Edge Detection benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
