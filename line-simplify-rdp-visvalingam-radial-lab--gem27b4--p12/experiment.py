#!/usr/bin/env python3
"""Exploratory R&D Lab P12 (Batch 27, V3): Polyline Simplification at Matched Vertex Budget (K=25 of N=200).

Compares 4 algorithms across 12 seeds on Smooth Curves vs Spiky GPS Tracks:
  - Uniform Subsampling (baseline)
  - Radial Distance (distance-threshold tuned to K vertices, padded to exact K for strict budget parity)
  - Ramer-Douglas-Peucker (RDP top-K max-perpendicular-error greedy)
  - Visvalingam-Whyatt (min effective triangle area removal to K vertices)

Preregistered Hypotheses:
  H1 (Max Error / Hausdorff): RDP reduces max perpendicular error by >= 40% vs Uniform on both Smooth and Spiky tracks.
  H2 (Area Preservation): Visvalingam-Whyatt achieves lower integral area distortion than RDP on Smooth curves.
  H3 (Spiky Tracks Area): Visvalingam-Whyatt also beats RDP on max perpendicular error on Spiky tracks.
"""
import argparse, heapq, json, math, random, statistics, sys
from pathlib import Path

SEEDS = list(range(2701, 2713))
N_PTS = 200
K_BUDGET = 25


def perp_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dy * dy
    if l2 == 0.0:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
    return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))


def tri_area(a, b, c):
    return 0.5 * abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]))


def simplify_uniform(pts, k):
    n = len(pts)
    idxs = sorted({round(i * (n - 1) / (k - 1)) for i in range(k)})
    return [pts[i] for i in idxs]


def simplify_rdp_topk(pts, k):
    n = len(pts)
    kept = {0, n - 1}
    heap = []

    def push_seg(i, j):
        if j - i <= 1:
            return
        best_d, best_m = -1.0, -1
        for m in range(i + 1, j):
            d = perp_dist(pts[m], pts[i], pts[j])
            if d > best_d:
                best_d, best_m = d, m
        if best_m != -1:
            heapq.heappush(heap, (-best_d, i, j, best_m))

    push_seg(0, n - 1)
    while len(kept) < k and heap:
        _, i, j, m = heapq.heappop(heap)
        kept.add(m)
        push_seg(i, m)
        push_seg(m, j)
    return [pts[i] for i in sorted(kept)]


def simplify_visvalingam(pts, k):
    n = len(pts)
    prev = [i - 1 for i in range(n)]
    nxt = [i + 1 for i in range(n)]
    alive = [True] * n
    area = [float("inf")] * n
    heap = []
    for i in range(1, n - 1):
        area[i] = tri_area(pts[i - 1], pts[i], pts[i + 1])
        heapq.heappush(heap, (area[i], i))
    rem = n
    max_removed = 0.0
    while rem > k and heap:
        a, i = heapq.heappop(heap)
        if not alive[i] or a != area[i]:
            continue
        alive[i] = False
        rem -= 1
        eff = max(a, max_removed)
        max_removed = eff
        l, r = prev[i], nxt[i]
        nxt[l] = r
        prev[r] = l
        if l > 0:
            area[l] = max(eff, tri_area(pts[prev[l]], pts[l], pts[r]))
            heapq.heappush(heap, (area[l], l))
        if r < n - 1:
            area[r] = max(eff, tri_area(pts[l], pts[r], pts[nxt[r]]))
            heapq.heappush(heap, (area[r], r))
    return [pts[i] for i in range(n) if alive[i]]


def simplify_radial(pts, k):
    """Binary-search radial distance threshold, then pad to exact K by largest radial gap for strict budget parity."""
    n = len(pts)
    lo, hi = 0.0, max(math.hypot(p[0] - pts[0][0], p[1] - pts[0][1]) for p in pts) + 1.0
    best_idxs = [0, n - 1]
    for _ in range(36):
        mid = 0.5 * (lo + hi)
        kept = [0]
        last = pts[0]
        for i in range(1, n - 1):
            if math.hypot(pts[i][0] - last[0], pts[i][1] - last[1]) >= mid:
                kept.append(i)
                last = pts[i]
        kept.append(n - 1)
        if len(kept) > k:
            lo = mid
        else:
            best_idxs = kept
            hi = mid
    # Pad to exact K vertices by splitting the widest radial-distance gap
    kept_set = set(best_idxs)
    while len(kept_set) < k:
        s_idxs = sorted(kept_set)
        best_cand = -1
        best_score = -1.0
        for s in range(len(s_idxs) - 1):
            i, j = s_idxs[s], s_idxs[s + 1]
            if j - i <= 1:
                continue
            for m in range(i + 1, j):
                d = min(
                    math.hypot(pts[m][0] - pts[i][0], pts[m][1] - pts[i][1]),
                    math.hypot(pts[m][0] - pts[j][0], pts[m][1] - pts[j][1]),
                )
                if d > best_score:
                    best_score = d
                    best_cand = m
        if best_cand == -1:
            break
        kept_set.add(best_cand)
    return [pts[i] for i in sorted(kept_set)]


def eval_metrics(orig, simp):
    pos_map = {p: i for i, p in enumerate(orig)}
    idxs = sorted(pos_map[p] for p in simp)
    max_err = 0.0
    area_dist = 0.0
    for s in range(len(idxs) - 1):
        i, j = idxs[s], idxs[s + 1]
        a, b = orig[i], orig[j]
        for m in range(i + 1, j):
            max_err = max(max_err, perp_dist(orig[m], a, b))
        poly = orig[i:j + 1]
        if len(poly) >= 3:
            sa = 0.0
            for t in range(len(poly)):
                p1, p2 = poly[t], poly[(t + 1) % len(poly)]
                sa += p1[0] * p2[1] - p2[0] * p1[1]
            area_dist += abs(sa) * 0.5
    return max_err, area_dist


def gen_track(kind: str, seed: int):
    rng = random.Random(seed)
    pts = []
    f1 = rng.uniform(1.5, 3.0)
    f2 = rng.uniform(4.0, 7.0)
    ph = rng.uniform(0, 2 * math.pi)
    for i in range(N_PTS):
        x = i / (N_PTS - 1) * 10.0
        y = 1.5 * math.sin(f1 * x * 0.4 + ph) + 0.6 * math.cos(f2 * x * 0.3)
        if kind == "spiky":
            y += rng.gauss(0, 0.08)
            if rng.random() < 0.07:
                y += rng.choice([-1, 1]) * rng.uniform(0.9, 1.8)
        pts.append((x, y))
    return pts


def run_self_test() -> int:
    for kind in ("smooth", "spiky"):
        for sd in SEEDS:
            pts = gen_track(kind, sd)
            for fn in (simplify_uniform, simplify_rdp_topk, simplify_visvalingam, simplify_radial):
                s = fn(pts, K_BUDGET)
                assert s[0] == pts[0] and s[-1] == pts[-1] and len(s) == K_BUDGET, f"{fn.__name__} gave {len(s)} on {kind}/{sd}"
    print("[PASS] P12 polyline simplification self-test passed (exact K=25 parity across all 4 algos x 24 tracks).")
    return 0


def run_benchmark():
    algos = [
        ("Uniform", simplify_uniform),
        ("Radial", simplify_radial),
        ("RDP", simplify_rdp_topk),
        ("Visvalingam", simplify_visvalingam),
    ]
    kinds = ["smooth", "spiky"]
    summary = {k: {} for k in kinds}
    for k in kinds:
        for name, fn in algos:
            errs, areas = [], []
            for sd in SEEDS:
                pts = gen_track(k, sd)
                simp = fn(pts, K_BUDGET)
                assert len(simp) == K_BUDGET
                me, ad = eval_metrics(pts, simp)
                errs.append(me)
                areas.append(ad)
            summary[k][name] = {
                "max_err_mean": round(statistics.mean(errs), 5),
                "max_err_std": round(statistics.stdev(errs), 5),
                "area_dist_mean": round(statistics.mean(areas), 5),
                "area_dist_std": round(statistics.stdev(areas), 5),
            }

    red_sm = (summary["smooth"]["Uniform"]["max_err_mean"] - summary["smooth"]["RDP"]["max_err_mean"]) / summary["smooth"]["Uniform"]["max_err_mean"] * 100
    red_sp = (summary["spiky"]["Uniform"]["max_err_mean"] - summary["spiky"]["RDP"]["max_err_mean"]) / summary["spiky"]["Uniform"]["max_err_mean"] * 100
    h1 = (red_sm >= 40.0) and (red_sp >= 40.0)
    h2 = summary["smooth"]["Visvalingam"]["area_dist_mean"] < summary["smooth"]["RDP"]["area_dist_mean"]
    h3 = summary["spiky"]["Visvalingam"]["max_err_mean"] < summary["spiky"]["RDP"]["max_err_mean"]

    verdict = "成立 (Supported)" if (h1 and h2 and h3) else ("部分成立 (Partially Supported)" if (h1 or h2 or h3) else "已否证 (Falsified)")
    res = {
        "batch_id": "20261230-gem-27b4",
        "project_id": "line-simplify-rdp-visvalingam-radial-lab--gem27b4--p12",
        "seeds": SEEDS,
        "n_pts": N_PTS,
        "k_budget": K_BUDGET,
        "summary": summary,
        "hypothesis_checks": {
            "H1_rdp_err_red_smooth_pct": round(red_sm, 2),
            "H1_rdp_err_red_spiky_pct": round(red_sp, 2),
            "H1_pass": h1,
            "H2_vw_vs_rdp_smooth_area": [summary["smooth"]["Visvalingam"]["area_dist_mean"], summary["smooth"]["RDP"]["area_dist_mean"]],
            "H2_pass": h2,
            "H3_vw_vs_rdp_spiky_maxerr": [summary["spiky"]["Visvalingam"]["max_err_mean"], summary["spiky"]["RDP"]["max_err_mean"]],
            "H3_pass": h3,
        },
        "official_verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = [a[0] for a in algos]
    colors = ["#64748b", "#f59e0b", "#38bdf8", "#10b981"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=150)
    for ax, metric, label, kind in [
        (axes[0], "max_err_mean", "Max Perpendicular Error (Spiky GPS)", "spiky"),
        (axes[1], "area_dist_mean", "Integral Area Distortion (Smooth Curve)", "smooth"),
    ]:
        vals = [summary[kind][n][metric] for n in names]
        stds = [summary[kind][n][metric.replace("_mean", "_std")] for n in names]
        bars = ax.bar(names, vals, yerr=stds, capsize=4, color=colors, edgecolor="#0f172a")
        ax.set_title(label, fontsize=11, fontweight="bold")
        ax.set_ylabel("Distortion (Lower is Better)")
        ax.grid(axis="y", alpha=0.3)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + max(vals) * 0.03, f"{v:.3f}", ha="center", va="bottom", fontsize=9)
    fig.suptitle("Polyline Simplification Benchmark (12 Seeds, N=200 -> K=25 Exact Parity)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"[P12] Verdict={verdict} | H1={h1} ({red_sm:.1f}%/{red_sp:.1f}%) H2={h2} H3={h3}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    run_benchmark()
