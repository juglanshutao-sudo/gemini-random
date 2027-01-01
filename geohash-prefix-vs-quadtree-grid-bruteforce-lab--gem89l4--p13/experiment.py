#!/usr/bin/env python3
"""Exploratory R&D (P13): Geohash 9-Cell Prefix Index vs Point Quadtree vs Brute-Force Radius Search."""
import json
import math
import random
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))
T_CRIT_11 = 2.201
BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"

def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e9, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11}

def gh_encode(lat, lon, precision=4):
    lat_lo, lat_hi = -90.0, 90.0
    lon_lo, lon_hi = -180.0, 180.0
    bits = []
    even = True
    while len(bits) < precision * 5:
        if even:
            mid = (lon_lo + lon_hi) * 0.5
            if lon >= mid: bits.append(1); lon_lo = mid
            else: bits.append(0); lon_hi = mid
        else:
            mid = (lat_lo + lat_hi) * 0.5
            if lat >= mid: bits.append(1); lat_lo = mid
            else: bits.append(0); lat_hi = mid
        even = not even
    out = []
    for i in range(0, len(bits), 5):
        v = 0
        for b in bits[i:i+5]: v = (v << 1) | b
        out.append(BASE32[v])
    return "".join(out)

def gh_9cells(lat, lon, precision=4):
    # Precision 4 cell size: dlat=180/2^10=0.17578125, dlon=360/2^10=0.3515625
    dlat = 180.0 / (2 ** (precision * 5 // 2))
    dlon = 360.0 / (2 ** ((precision * 5 + 1) // 2))
    cells = set()
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            nlat = max(-89.999, min(89.999, lat + di * dlat))
            nlon = ((lon + dj * dlon + 180.0) % 360.0) - 180.0
            cells.add(gh_encode(nlat, nlon, precision))
    return cells

class QuadNode:
    __slots__ = ("x0","y0","x1","y1","pts","children")
    def __init__(self, x0, y0, x1, y1):
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.pts = []
        self.children = None
    def insert(self, pt, cap=16, depth=0):
        if self.children is None:
            self.pts.append(pt)
            if len(self.pts) > cap and depth < 10:
                mx = (self.x0 + self.x1) * 0.5
                my = (self.y0 + self.y1) * 0.5
                self.children = [
                    QuadNode(self.x0, self.y0, mx, my), QuadNode(mx, self.y0, self.x1, my),
                    QuadNode(self.x0, my, mx, self.y1), QuadNode(mx, my, self.x1, self.y1)
                ]
                for p in self.pts:
                    self._child(p, mx, my).insert(p, cap, depth + 1)
                self.pts = None
        else:
            mx = (self.x0 + self.x1) * 0.5
            my = (self.y0 + self.y1) * 0.5
            self._child(pt, mx, my).insert(pt, cap, depth + 1)
    def _child(self, pt, mx, my):
        idx = (1 if pt[1] >= mx else 0) + (2 if pt[0] >= my else 0)
        return self.children[idx]
    def query(self, lat, lon, r, out, stats):
        if lon + r < self.x0 or lon - r > self.x1 or lat + r < self.y0 or lat - r > self.y1:
            return
        if self.children is None:
            r2 = r * r
            stats[0] += len(self.pts)
            for p in self.pts:
                if (p[0] - lat)**2 + (p[1] - lon)**2 <= r2:
                    out.append(p)
        else:
            for ch in self.children:
                ch.query(lat, lon, r, out, stats)

def run_seed(seed):
    rng = random.Random(seed)
    N = 4000
    # Mixture of clustered cities + uniform background in [-5, 5]x[-5, 5] crossing (0,0) equator/meridian seam
    pts = []
    centers = [(-2.0, -1.5), (0.0, 0.0), (2.2, 1.8), (-1.5, 2.5)]
    for i in range(N):
        if i < N * 0.7:
            clat, clon = centers[i % len(centers)]
            lat = max(-5.0, min(5.0, rng.gauss(clat, 0.6)))
            lon = max(-5.0, min(5.0, rng.gauss(clon, 0.6)))
        else:
            lat, lon = rng.uniform(-5.0, 5.0), rng.uniform(-5.0, 5.0)
        pts.append((lat, lon, i))

    queries = [(rng.uniform(-4.5, 4.5), rng.uniform(-4.5, 4.5)) for _ in range(100)]
    r = 0.15  # smaller than precision-4 cell height (0.1757 deg) -> guaranteed 100% recall with 9-cell!
    assert r <= min(180.0 / (2 ** 10), 360.0 / (2 ** 10)), "Radius exceeds precision-4 Geohash cell width"

    # Build + Query Geohash
    tb0 = time.perf_counter()
    gh_map = {}
    for p in pts:
        gh_map.setdefault(gh_encode(p[0], p[1], 4), []).append(p)
    gh_build_ms = (time.perf_counter() - tb0) * 1000.0
    tq0 = time.perf_counter()
    gh_cand = 0
    gh_sets = []
    r2 = r * r
    for qlat, qlon in queries:
        res = []
        for code in gh_9cells(qlat, qlon, 4):
            b = gh_map.get(code)
            if b:
                gh_cand += len(b)
                for p in b:
                    if (p[0] - qlat)**2 + (p[1] - qlon)**2 <= r2:
                        res.append(p[2])
        gh_sets.append(set(res))
    gh_query_ms = (time.perf_counter() - tq0) * 1000.0
    gh_ms = gh_build_ms + gh_query_ms

    # Build + Query Quadtree
    tb0 = time.perf_counter()
    qt = QuadNode(-5.1, -5.1, 5.1, 5.1)
    for p in pts: qt.insert(p)
    qt_build_ms = (time.perf_counter() - tb0) * 1000.0
    tq0 = time.perf_counter()
    qt_cand = 0
    qt_sets = []
    for qlat, qlon in queries:
        out = []; st = [0]
        qt.query(qlat, qlon, r, out, st)
        qt_cand += st[0]
        qt_sets.append({p[2] for p in out})
    qt_query_ms = (time.perf_counter() - tq0) * 1000.0
    qt_ms = qt_build_ms + qt_query_ms

    # Brute force
    t0 = time.perf_counter()
    bf_sets = []
    for qlat, qlon in queries:
        bf_sets.append({p[2] for p in pts if (p[0] - qlat)**2 + (p[1] - qlon)**2 <= r2})
    bf_ms = (time.perf_counter() - t0) * 1000.0
    bf_cand = N * len(queries)

    assert gh_sets == bf_sets, "Geohash 9-cell missed points!"
    assert qt_sets == bf_sets, "Quadtree missed points!"
    return {
        "gh_cand": gh_cand / len(queries), "qt_cand": qt_cand / len(queries), "bf_cand": bf_cand / len(queries),
        "gh_ms": gh_ms, "qt_ms": qt_ms, "bf_ms": bf_ms, "gh_build_ms": gh_build_ms, "gh_query_ms": gh_query_ms, "qt_build_ms": qt_build_ms, "qt_query_ms": qt_query_ms
    }

def main():
    rows = [run_seed(s) for s in SEEDS]
    def avg(k): return sum(x[k] for x in rows) / len(rows)
    gh_red_bf = 1.0 - avg("gh_cand") / avg("bf_cand")
    gh_speedup_qt = (avg("qt_ms") - avg("gh_ms")) / avg("qt_ms")
    t_gh_bf = paired_t([x["bf_cand"] for x in rows], [x["gh_cand"] for x in rows])
    t_gh_qt_ms = paired_t([x["qt_ms"] for x in rows], [x["gh_ms"] for x in rows])
    t_qt_gh_cand = paired_t([x["qt_cand"] for x in rows], [x["gh_cand"] for x in rows])

    cand_ok = gh_red_bf >= 0.75 and t_gh_bf["significant"]
    speed_ok = gh_speedup_qt >= 0.20 and t_gh_qt_ms["significant"]
    if cand_ok and speed_ok:
        verdict = "成立"
    elif cand_ok and not speed_ok:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    summary = {
        "seeds": len(SEEDS),
        "avg_candidates": {"geohash_9cell": round(avg("gh_cand"), 2), "quadtree": round(avg("qt_cand"), 2), "brute_force": round(avg("bf_cand"), 2)},
        "avg_total_ms": {"geohash_9cell": round(avg("gh_ms"), 2), "quadtree": round(avg("qt_ms"), 2), "brute_force": round(avg("bf_ms"), 2)},
        "geohash_cand_reduction_vs_bf": round(gh_red_bf, 4),
        "geohash_time_saving_vs_quadtree": round(gh_speedup_qt, 4),
        "t_test_bf_minus_gh_cand": t_gh_bf,
        "avg_build_ms": {"geohash_9cell": round(avg("gh_build_ms"), 2), "quadtree": round(avg("qt_build_ms"), 2)},
        "avg_query_ms": {"geohash_9cell": round(avg("gh_query_ms"), 2), "quadtree": round(avg("qt_query_ms"), 2), "brute_force": round(avg("bf_ms"), 2)},
        "t_test_qt_minus_gh_cand": t_qt_gh_cand,
        "t_test_qt_minus_gh_ms": t_gh_qt_ms,
        "recall_verified": 1.0,
        "verdict": verdict
    }
    with open("geohash-prefix-vs-quadtree-grid-bruteforce-lab--gem89l4--p13/results.json", "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=140)
    labels = ["Geohash\n(9-Cell)", "Point\nQuadtree", "Brute-Force"]
    colors = ["#0ea5e9", "#8b5cf6", "#64748b"]
    cvals = [avg("gh_cand"), avg("qt_cand"), avg("bf_cand")]
    tvals = [avg("gh_ms"), avg("qt_ms"), avg("bf_ms")]
    for ax, vals, ylab, ttl in [(axes[0], cvals, "Mean Candidates / Query", "Candidate Prune Efficiency (100% Recall)"),
                                (axes[1], tvals, "Build + 100 Queries (ms)", "End-to-End Throughput (ms)")]:
        bars = ax.bar(labels, vals, color=colors, width=0.52)
        ax.set_ylabel(ylab); ax.set_title(ttl, fontsize=11, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for b, v in zip(bars, vals):
            ax.text(b.get_x()+b.get_width()/2, v + max(vals)*0.02, f"{v:.1f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
        ax.set_ylim(0, max(vals)*1.18)
    en_v = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig.suptitle(f"P13: Geohash 9-Cell vs Quadtree & Brute-Force (12 Seeds) — Verdict: {en_v}", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig("geohash-prefix-vs-quadtree-grid-bruteforce-lab--gem89l4--p13/benchmark_plot.png")
    plt.close()
    print("P13 DONE:", json.dumps(summary, ensure_ascii=False))

if __name__ == "__main__":
    main()
