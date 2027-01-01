#!/usr/bin/env python3
"""Exploratory R&D (P15): KD-Tree vs Ball-Tree vs Brute-Force Nearest Neighbor under Curse of Dimensionality (V3)."""
import json, math, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(400, 412))
T_CRIT = 2.201


def dist2(a, b):
    s = 0.0
    for x, y in zip(a, b):
        d = x - y
        s += d * d
    return s


class KDNode:
    __slots__ = ("pt", "axis", "left", "right")
    def __init__(self, pt, axis, left, right):
        self.pt = pt; self.axis = axis; self.left = left; self.right = right


def build_kd(pts, depth=0):
    if not pts:
        return None
    d = len(pts[0])
    axis = depth % d
    pts_sorted = sorted(pts, key=lambda p: p[axis])
    mid = len(pts_sorted) // 2
    return KDNode(pts_sorted[mid], axis, build_kd(pts_sorted[:mid], depth+1), build_kd(pts_sorted[mid+1:], depth+1))


def query_kd(root, q):
    best_d2 = float("inf")
    visited = 0
    stack = [root]
    while stack:
        node = stack.pop()
        if node is None:
            continue
        visited += 1
        d2 = dist2(node.pt, q)
        if d2 < best_d2:
            best_d2 = d2
        diff = q[node.axis] - node.pt[node.axis]
        near, far = (node.left, node.right) if diff <= 0 else (node.right, node.left)
        if diff * diff < best_d2 and far is not None:
            stack.append(far)
        if near is not None:
            stack.append(near)
    return best_d2, visited


class BallNode:
    __slots__ = ("center", "radius", "pts", "left", "right")
    def __init__(self, center, radius, pts=None, left=None, right=None):
        self.center = center; self.radius = radius; self.pts = pts; self.left = left; self.right = right


def build_ball(pts, leaf_size=12):
    if not pts:
        return None
    d = len(pts[0])
    n = len(pts)
    center = [sum(p[j] for p in pts) / n for j in range(d)]
    radius = math.sqrt(max(dist2(p, center) for p in pts))
    if n <= leaf_size:
        return BallNode(center, radius, pts=pts)
    spreads = [max(p[j] for p in pts) - min(p[j] for p in pts) for j in range(d)]
    axis = max(range(d), key=lambda j: spreads[j])
    pts_sorted = sorted(pts, key=lambda p: p[axis])
    mid = n // 2
    return BallNode(center, radius, left=build_ball(pts_sorted[:mid], leaf_size), right=build_ball(pts_sorted[mid:], leaf_size))


def query_ball(root, q):
    best_d2 = float("inf")
    best_d = float("inf")
    visited = 0
    stack = [root]
    while stack:
        node = stack.pop()
        if node is None:
            continue
        dc = math.sqrt(dist2(node.center, q))
        if dc - node.radius >= best_d:
            continue
        if node.pts is not None:
            for p in node.pts:
                visited += 1
                d2 = dist2(p, q)
                if d2 < best_d2:
                    best_d2 = d2
                    best_d = math.sqrt(d2)
        else:
            dl2 = dist2(node.left.center, q)
            dr2 = dist2(node.right.center, q)
            if dl2 <= dr2:
                stack.append(node.right); stack.append(node.left)
            else:
                stack.append(node.left); stack.append(node.right)
    return best_d2, visited


def query_brute(pts, q):
    best = float("inf")
    for p in pts:
        d2 = dist2(p, q)
        if d2 < best:
            best = d2
    return best, len(pts)


def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = sum(d) / len(d)
    var = sum((x - m) ** 2 for x in d) / (len(d) - 1)
    if var <= 1e-18:
        return m, 0.0, 0.0, False
    t = m / math.sqrt(var / len(d))
    return m, math.sqrt(var), t, abs(t) > T_CRIT


def main():
    dims = [2, 6, 12, 20]
    N = 1200
    Q = 40
    # Warmup
    w_pts = [[random.Random(0).random() for _ in range(2)] for _ in range(60)]
    query_kd(build_kd(w_pts), w_pts[0]); query_ball(build_ball(w_pts), w_pts[0]); query_brute(w_pts, w_pts[0])
    assert build_ball([]) is None and build_kd([]) is None

    results = {"seeds": SEEDS, "t_crit": T_CRIT, "N": N, "Q": Q, "dims": {}}
    for d in dims:
        t_kd, t_ball, t_bf = [], [], []
        v_kd, v_ball = [], []
        for s in SEEDS:
            rng = random.Random(s + d * 100)
            pts = [[rng.random() for _ in range(d)] for _ in range(N)]
            queries = [[rng.random() for _ in range(d)] for _ in range(Q)]
            kd = build_kd(pts)
            bt = build_ball(pts)

            order_rng = random.Random(s * 23 + d)
            methods = ["kd", "ball", "brute"]
            order_rng.shuffle(methods)
            timings = {}
            res_map = {}
            vis_map = {}
            for mname in methods:
                t0 = time.perf_counter()
                out_d2 = []; v_sum = 0
                if mname == "kd":
                    for q in queries:
                        d2, v = query_kd(kd, q); out_d2.append(d2); v_sum += v
                elif mname == "ball":
                    for q in queries:
                        d2, v = query_ball(bt, q); out_d2.append(d2); v_sum += v
                else:
                    for q in queries:
                        d2, v = query_brute(pts, q); out_d2.append(d2); v_sum += v
                t1 = time.perf_counter()
                timings[mname] = (t1 - t0) * 1000.0
                res_map[mname] = out_d2
                vis_map[mname] = v_sum / Q

            for a, b, c in zip(res_map["kd"], res_map["ball"], res_map["brute"]):
                assert abs(a - c) < 1e-9 and abs(b - c) < 1e-9, "Exact NN mismatch!"
            t_kd.append(timings["kd"]); t_ball.append(timings["ball"]); t_bf.append(timings["brute"])
            v_kd.append(vis_map["kd"]); v_ball.append(vis_map["ball"])

        _, _, tv_kb, sig_kb = paired_t(t_bf, t_kd)
        _, _, tv_bb, sig_bb = paired_t(t_bf, t_ball)
        _, _, tv_kd_bt, sig_kd_bt = paired_t(t_kd, t_ball)
        results["dims"][str(d)] = {
            "kd_ms": round(statistics.mean(t_kd), 3),
            "kd_std": round(statistics.stdev(t_kd), 3),
            "ball_ms": round(statistics.mean(t_ball), 3),
            "ball_std": round(statistics.stdev(t_ball), 3),
            "brute_ms": round(statistics.mean(t_bf), 3),
            "brute_std": round(statistics.stdev(t_bf), 3),
            "kd_visited_pct": round(100.0 * statistics.mean(v_kd) / N, 1),
            "ball_visited_pct": round(100.0 * statistics.mean(v_ball) / N, 1),
            "speedup_kd_vs_brute": round(sum(t_bf) / sum(t_kd), 3),
            "speedup_ball_vs_brute": round(sum(t_bf) / sum(t_ball), 3),
            "paired_t_brute_minus_kd": round(tv_kb, 3),
            "sig_kd_vs_brute": sig_kb,
            "paired_t_brute_minus_ball": round(tv_bb, 3),
            "sig_ball_vs_brute": sig_bb,
            "paired_t_kd_minus_ball": round(tv_kd_bt, 3),
            "sig_kd_vs_ball": sig_kd_bt,
        }
    low_d_win = results["dims"]["2"]["speedup_kd_vs_brute"] >= 3.0 and results["dims"]["2"]["sig_kd_vs_brute"]
    high_d_degrade = results["dims"]["20"]["kd_visited_pct"] >= 60.0 and results["dims"]["20"]["kd_ms"] >= results["dims"]["20"]["brute_ms"]
    results["verdict"] = "有条件成立" if (low_d_win and high_d_degrade) else ("成立" if low_d_win else "已否证")

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, ensure_ascii=False)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.5), dpi=130)
    ax1.errorbar(dims, [results["dims"][str(d)]["kd_ms"] for d in dims],
                 yerr=[results["dims"][str(d)]["kd_std"] for d in dims],
                 fmt="o-", capsize=3, label="KD-Tree", color="#2563eb", lw=2)
    ax1.errorbar(dims, [results["dims"][str(d)]["ball_ms"] for d in dims],
                 yerr=[results["dims"][str(d)]["ball_std"] for d in dims],
                 fmt="s-", capsize=3, label="Ball-Tree (d2 leaf)", color="#10b981", lw=2)
    ax1.errorbar(dims, [results["dims"][str(d)]["brute_ms"] for d in dims],
                 yerr=[results["dims"][str(d)]["brute_std"] for d in dims],
                 fmt="^--", capsize=3, label="Brute-Force Scan", color="#ef4444", lw=2)
    ax1.set_xlabel("Dimension d")
    ax1.set_ylabel("Query Time (ms ± std, 40 queries, N=1200)")
    ax1.set_title("Exact NN Runtime vs Dimension")
    ax1.legend(); ax1.grid(alpha=0.3)

    ax2.plot(dims, [results["dims"][str(d)]["kd_visited_pct"] for d in dims], "o-", label="KD-Tree % Points Visited", color="#2563eb", lw=2)
    ax2.plot(dims, [results["dims"][str(d)]["ball_visited_pct"] for d in dims], "s-", label="Ball-Tree % Points Visited", color="#10b981", lw=2)
    ax2.axhline(100, color="#ef4444", ls="--", label="Brute-Force (100%)")
    ax2.set_xlabel("Dimension d")
    ax2.set_ylabel("Dataset Visited (%)")
    ax2.set_title("Pruning Collapse (Curse of Dimensionality)")
    ax2.legend(); ax2.grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    plt.close()
    print("P15 DONE:", json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
