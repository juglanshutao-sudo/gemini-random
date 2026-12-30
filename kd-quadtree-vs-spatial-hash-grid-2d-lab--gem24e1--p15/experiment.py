#!/usr/bin/env python3
"""12-seed Exploratory R&D: 2D Range Queries (Brute-Force vs Spatial Hash Grid vs Point Quadtree vs KD-Tree, V3)."""
import argparse, gc, json, math, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(2451, 2463))

class SpatialHashGrid:
    def __init__(self, cell_size):
        self.cs = cell_size
        self.cells = {}

    def build(self, pts):
        inv = 1.0 / self.cs
        cells = {}
        for idx, (x, y) in enumerate(pts):
            k = (int(math.floor(x * inv)), int(math.floor(y * inv)))
            cells.setdefault(k, []).append((idx, x, y))
        self.cells = cells

    def query(self, qx, qy, r):
        r2 = r * r; inv = 1.0 / self.cs
        cx0 = int(math.floor((qx - r) * inv)); cx1 = int(math.floor((qx + r) * inv))
        cy0 = int(math.floor((qy - r) * inv)); cy1 = int(math.floor((qy + r) * inv))
        hits = []; checks = 0
        for cx in range(cx0, cx1 + 1):
            for cy in range(cy0, cy1 + 1):
                bucket = self.cells.get((cx, cy))
                if not bucket:
                    continue
                for idx, x, y in bucket:
                    checks += 1
                    dx = x - qx; dy = y - qy
                    if dx*dx + dy*dy <= r2:
                        hits.append(idx)
        return hits, checks

class QuadNode:
    __slots__ = ("x0", "y0", "x1", "y1", "pts", "children")
    def __init__(self, x0, y0, x1, y1):
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.pts = []; self.children = None

class PointQuadtree:
    def __init__(self, x0=0.0, y0=0.0, x1=100.0, y1=100.0, cap=12, max_depth=10):
        self.root = QuadNode(x0, y0, x1, y1)
        self.cap = cap; self.max_depth = max_depth

    def _insert(self, node, item, depth):
        if node.children is None:
            node.pts.append(item)
            if len(node.pts) > self.cap and depth < self.max_depth:
                mx = 0.5 * (node.x0 + node.x1); my = 0.5 * (node.y0 + node.y1)
                node.children = [
                    QuadNode(node.x0, node.y0, mx, my),
                    QuadNode(mx, node.y0, node.x1, my),
                    QuadNode(node.x0, my, mx, node.y1),
                    QuadNode(mx, my, node.x1, node.y1),
                ]
                old = node.pts; node.pts = []
                for it in old:
                    self._insert_child(node, it, depth + 1)
            return
        self._insert_child(node, item, depth + 1)

    def _insert_child(self, node, item, depth):
        _, x, y = item
        mx = 0.5 * (node.x0 + node.x1); my = 0.5 * (node.y0 + node.y1)
        ci = (1 if x >= mx else 0) + (2 if y >= my else 0)
        self._insert(node.children[ci], item, depth)

    def build(self, pts):
        for idx, (x, y) in enumerate(pts):
            if not (self.root.x0 <= x <= self.root.x1 and self.root.y0 <= y <= self.root.y1):
                raise ValueError(f"Point {(x, y)} outside quadtree bounds")
            self._insert(self.root, (idx, x, y), 0)

    def query(self, qx, qy, r):
        r2 = r * r; hits = []; checks = 0
        stack = [self.root]
        while stack:
            node = stack.pop()
            cx = min(max(qx, node.x0), node.x1); cy = min(max(qy, node.y0), node.y1)
            if (cx - qx)**2 + (cy - qy)**2 > r2:
                continue
            if node.children is None:
                for idx, x, y in node.pts:
                    checks += 1
                    dx = x - qx; dy = y - qy
                    if dx*dx + dy*dy <= r2:
                        hits.append(idx)
            else:
                stack.extend(node.children)
        return hits, checks

class KDNode:
    __slots__ = ("axis", "split", "pts", "left", "right")
    def __init__(self, axis=0, split=0.0, pts=None, left=None, right=None):
        self.axis = axis; self.split = split; self.pts = pts; self.left = left; self.right = right

class KDTree2D:
    def __init__(self, leaf_size=12):
        self.leaf_size = leaf_size
        self.root = None

    def _build(self, items, depth):
        if len(items) <= self.leaf_size:
            return KDNode(pts=items)
        axis = depth & 1
        items.sort(key=lambda it: it[axis + 1])
        mid = len(items) // 2
        split = items[mid][axis + 1]
        return KDNode(axis=axis, split=split, left=self._build(items[:mid], depth + 1), right=self._build(items[mid:], depth + 1))

    def build(self, pts):
        items = [(i, x, y) for i, (x, y) in enumerate(pts)]
        self.root = self._build(items, 0)

    def query(self, qx, qy, r):
        r2 = r * r; hits = []; checks = 0
        stack = [self.root]
        while stack:
            node = stack.pop()
            if node.pts is not None:
                for idx, x, y in node.pts:
                    checks += 1
                    dx = x - qx; dy = y - qy
                    if dx*dx + dy*dy <= r2:
                        hits.append(idx)
            else:
                qval = qx if node.axis == 0 else qy
                if qval - r <= node.split:
                    stack.append(node.left)
                if qval + r >= node.split:
                    stack.append(node.right)
        return hits, checks

def brute_query(pts, qx, qy, r):
    r2 = r * r; hits = []
    for idx, (x, y) in enumerate(pts):
        dx = x - qx; dy = y - qy
        if dx*dx + dy*dy <= r2:
            hits.append(idx)
    return hits, len(pts)

def gen_points(n, mode, rng):
    if mode == "uniform":
        return [(rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(n)]
    centers = [(25.0, 25.0), (75.0, 30.0), (50.0, 75.0)]
    pts = []
    for i in range(n):
        if i < int(n * 0.85):
            cx, cy = centers[i % 3]
            x = min(99.99, max(0.01, cx + rng.gauss(0, 0.8)))
            y = min(99.99, max(0.01, cy + rng.gauss(0, 0.8)))
            pts.append((x, y))
        else:
            pts.append((rng.uniform(0, 100), rng.uniform(0, 100)))
    return pts

def self_test():
    rng = random.Random(123)
    pts = gen_points(200, "skewed", rng)
    sh = SpatialHashGrid(cell_size=5.0); sh.build(pts)
    qt = PointQuadtree(); qt.build(pts)
    kd = KDTree2D(); kd.build(pts)
    for _ in range(20):
        qx, qy = rng.uniform(0, 100), rng.uniform(0, 100)
        b_h, _ = brute_query(pts, qx, qy, 4.0)
        s_h, _ = sh.query(qx, qy, 4.0)
        q_h, _ = qt.query(qx, qy, 4.0)
        k_h, _ = kd.query(qx, qy, 4.0)
        assert sorted(b_h) == sorted(s_h) == sorted(q_h) == sorted(k_h)
    print("[PASS] P15 2D Spatial Index V3 exactness self-test passed (Brute/Hash/Quadtree/KDTree)")

def run_experiment():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    n_pts = 1500; n_q = 120; radius = 2.5
    modes = ["uniform", "skewed"]
    algos = ["BruteForce", "SpatialHash", "Quadtree", "KDTree"]
    summary = {}
    for mode in modes:
        res = {k: {"ms": [], "checks": [], "build_ms": []} for k in algos}
        for s in SEEDS:
            rng = random.Random(s)
            pts = gen_points(n_pts, mode, rng)
            queries = [pts[rng.randrange(n_pts)] for _ in range(n_q)]

            t0 = time.perf_counter(); sh = SpatialHashGrid(cell_size=5.0); sh.build(pts)
            res["SpatialHash"]["build_ms"].append((time.perf_counter() - t0)*1000)

            t0 = time.perf_counter(); qt = PointQuadtree(0, 0, 100, 100, cap=12, max_depth=10); qt.build(pts)
            res["Quadtree"]["build_ms"].append((time.perf_counter() - t0)*1000)

            t0 = time.perf_counter(); kd = KDTree2D(leaf_size=12); kd.build(pts)
            res["KDTree"]["build_ms"].append((time.perf_counter() - t0)*1000)
            res["BruteForce"]["build_ms"].append(0.0)

            for name, fn in [
                ("BruteForce", lambda qx, qy: brute_query(pts, qx, qy, radius)),
                ("SpatialHash", lambda qx, qy: sh.query(qx, qy, radius)),
                ("Quadtree", lambda qx, qy: qt.query(qx, qy, radius)),
                ("KDTree", lambda qx, qy: kd.query(qx, qy, radius)),
            ]:
                gc.collect()
                t0 = time.perf_counter()
                chk = 0
                for qx, qy in queries:
                    _, c = fn(qx, qy)
                    chk += c
                res[name]["ms"].append((time.perf_counter() - t0) * 1000)
                res[name]["checks"].append(chk / n_q)

        summary[mode] = {
            k: {
                "mean_ms": round(statistics.mean(v["ms"]), 3),
                "std_ms": round(statistics.stdev(v["ms"]), 3),
                "mean_checks": round(statistics.mean(v["checks"]), 1),
                "std_checks": round(statistics.stdev(v["checks"]), 1),
                "mean_build_ms": round(statistics.mean(v["build_ms"]), 3),
            } for k, v in res.items()
        }

    u_sh_vs_bf = summary["uniform"]["BruteForce"]["mean_ms"] / max(summary["uniform"]["SpatialHash"]["mean_ms"], 1e-6)
    h1_pass = (u_sh_vs_bf >= 5.0) and (summary["uniform"]["SpatialHash"]["mean_ms"] < summary["uniform"]["Quadtree"]["mean_ms"]) and (summary["uniform"]["SpatialHash"]["mean_ms"] < summary["uniform"]["KDTree"]["mean_ms"])
    h2_pass = (summary["skewed"]["Quadtree"]["mean_ms"] < summary["skewed"]["SpatialHash"]["mean_ms"]) or (summary["skewed"]["KDTree"]["mean_ms"] < summary["skewed"]["SpatialHash"]["mean_ms"])

    if h1_pass and h2_pass:
        verdict_zh, verdict_en = "成立", "Supported"
    elif h1_pass or h2_pass:
        verdict_zh, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict_zh, verdict_en = "已否证", "Refuted"

    payload = {
        "experiment": "2D Fixed-Radius Range Queries: BruteForce vs SpatialHash vs Quadtree vs KDTree (N=1500, 120 queries, r=2.5, 12 seeds)",
        "seeds": SEEDS,
        "hypothesis": "H1: On uniform distributions, SpatialHash beats BruteForce by >=5x and is faster than both Quadtree and KDTree. H2: On skewed 3-hotspot distributions (sigma=0.8, r=2.5), an adaptive tree (Quadtree or KDTree) beats fixed-cell SpatialHash in wall-clock query time.",
        "failure_criteria": "If either H1 or H2 fails across 12 seeds, downgrade verdict honestly.",
        "metrics": {
            "uniform_sh_speedup_vs_bf": round(u_sh_vs_bf, 2),
            "skewed_qt_speedup_over_sh": round(summary["skewed"]["SpatialHash"]["mean_ms"] / max(summary["skewed"]["Quadtree"]["mean_ms"], 1e-6), 2),
            "skewed_kd_speedup_over_sh": round(summary["skewed"]["SpatialHash"]["mean_ms"] / max(summary["skewed"]["KDTree"]["mean_ms"], 1e-6), 2),
        },
        "summary": summary,
        "official_verdict": verdict_zh,
        "verdict_en": verdict_en,
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.9))
    cols = ["#64748b", "#0ea5e9", "#22c55e", "#f59e0b"]
    x = [0, 1]; w = 0.19
    max_ms = max(summary[m][a]["mean_ms"] + summary[m][a]["std_ms"] for m in modes for a in algos)
    for idx, a in enumerate(algos):
        means = [summary[m][a]["mean_ms"] for m in modes]
        stds = [summary[m][a]["std_ms"] for m in modes]
        axes[0].bar([xi + (idx-1.5)*w for xi in x], means, width=w, yerr=stds, capsize=3, label=a, color=cols[idx])
    axes[0].set_xticks(x); axes[0].set_xticklabels(["Uniform (N=1500)", "3-Hotspot Skewed (N=1500)"])
    axes[0].set_ylabel("120-Query Runtime (ms, +/- 1 SD)")
    axes[0].set_title("Wall-Clock Range Query Runtime")
    axes[0].set_ylim(0, max_ms * 1.25)
    axes[0].legend(loc="upper center", ncol=2); axes[0].grid(axis="y", alpha=0.3)

    for idx, a in enumerate(algos):
        means = [summary[m][a]["mean_checks"] for m in modes]
        axes[1].bar([xi + (idx-1.5)*w for xi in x], means, width=w, label=a, color=cols[idx])
    axes[1].set_xticks(x); axes[1].set_xticklabels(["Uniform (N=1500)", "3-Hotspot Skewed (N=1500)"])
    axes[1].set_ylabel("Mean Distance Checks per Query")
    axes[1].set_title("Candidate Filtering Efficiency")
    axes[1].set_ylim(0, 1850)
    axes[1].legend(loc="upper center", ncol=2); axes[1].grid(axis="y", alpha=0.3)

    fig.suptitle(f"2D Spatial Range Queries (12 Seeds): Brute vs Hash vs Quadtree vs KD-Tree — Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print(f"[DONE] P15 V3 verdict={verdict_zh} ({verdict_en}) | Uniform SH/QT/KD={summary['uniform']['SpatialHash']['mean_ms']}/{summary['uniform']['Quadtree']['mean_ms']}/{summary['uniform']['KDTree']['mean_ms']}ms | Skewed SH/QT/KD={summary['skewed']['SpatialHash']['mean_ms']}/{summary['skewed']['Quadtree']['mean_ms']}/{summary['skewed']['KDTree']['mean_ms']}ms")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        self_test(); run_experiment()
