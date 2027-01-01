#!/usr/bin/env python3
"""Exploratory R&D: Binned SAH BVH (Front-to-Back) vs Median BVH vs Uniform Grid vs Brute-Force 2D Ray Intersection."""
import json
import math
import os
import random
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(8801, 8813))
T_CRIT_11 = 2.201


def ray_aabb(ox, oy, inv_dx, inv_dy, xmin, ymin, xmax, ymax, tmax):
    t1 = (xmin - ox) * inv_dx
    t2 = (xmax - ox) * inv_dx
    tmin = min(t1, t2)
    tmax_x = max(t1, t2)
    t3 = (ymin - oy) * inv_dy
    t4 = (ymax - oy) * inv_dy
    tmin = max(tmin, min(t3, t4))
    tmax_y = max(t3, t4)
    hit_max = min(tmax_x, tmax_y, tmax)
    if hit_max >= max(0.0, tmin):
        return max(0.0, tmin)
    return None


def bounds_of(boxes, indices):
    x0 = min(boxes[i][0] for i in indices)
    y0 = min(boxes[i][1] for i in indices)
    x1 = max(boxes[i][2] for i in indices)
    y1 = max(boxes[i][3] for i in indices)
    return (x0, y0, x1, y1)


def perim(b):
    return 2.0 * ((b[2] - b[0]) + (b[3] - b[1]))


class BVHNode:
    __slots__ = ("bbox", "left", "right", "prim_ids")
    def __init__(self, bbox, left=None, right=None, prim_ids=None):
        self.bbox = bbox
        self.left = left
        self.right = right
        self.prim_ids = prim_ids


def build_bvh(boxes, indices, mode="sah", leaf_size=4):
    bbox = bounds_of(boxes, indices)
    if len(indices) <= leaf_size:
        return BVHNode(bbox, prim_ids=indices)
    centroids = [(i, 0.5 * (boxes[i][0] + boxes[i][2]), 0.5 * (boxes[i][1] + boxes[i][3])) for i in indices]
    if mode == "median":
        axis = 0 if (bbox[2] - bbox[0]) >= (bbox[3] - bbox[1]) else 1
        centroids.sort(key=lambda t: t[1 + axis])
        mid = len(centroids) // 2
        left_ids = [t[0] for t in centroids[:mid]]
        right_ids = [t[0] for t in centroids[mid:]]
        return BVHNode(bbox, build_bvh(boxes, left_ids, mode, leaf_size), build_bvh(boxes, right_ids, mode, leaf_size))

    # Binned SAH (8 bins on both axes)
    best_cost = float("inf")
    best_split = None
    parent_p = max(1e-9, perim(bbox))
    for axis in (0, 1):
        cmin = min(t[1 + axis] for t in centroids)
        cmax = max(t[1 + axis] for t in centroids)
        if cmax - cmin < 1e-9:
            continue
        bins = [[] for _ in range(8)]
        for t in centroids:
            bi = min(7, int(8 * (t[1 + axis] - cmin) / (cmax - cmin)))
            bins[bi].append(t[0])
        for s in range(1, 8):
            l_ids = [i for b in bins[:s] for i in b]
            r_ids = [i for b in bins[s:] for i in b]
            if not l_ids or not r_ids:
                continue
            cost = (perim(bounds_of(boxes, l_ids)) * len(l_ids) + perim(bounds_of(boxes, r_ids)) * len(r_ids)) / parent_p
            if cost < best_cost:
                best_cost = cost
                best_split = (l_ids, r_ids)
    if best_split is None:
        return BVHNode(bbox, prim_ids=indices)
    return BVHNode(bbox, build_bvh(boxes, best_split[0], mode, leaf_size), build_bvh(boxes, best_split[1], mode, leaf_size))


def trace_bvh(root, boxes, ox, oy, dx, dy):
    """Front-to-back ordered BVH traversal with early child pruning."""
    inv_dx = 1.0 / dx if abs(dx) > 1e-12 else 1e18
    inv_dy = 1.0 / dy if abs(dy) > 1e-12 else 1e18
    best_t = float("inf")
    best_id = -1
    tests = 1
    t_root = ray_aabb(ox, oy, inv_dx, inv_dy, *root.bbox, best_t)
    if t_root is None:
        return best_id, best_t, tests
    stack = [(root, t_root)]
    while stack:
        node, t_node = stack.pop()
        if t_node >= best_t:
            continue
        if node.prim_ids is not None:
            for pid in node.prim_ids:
                tests += 1
                t = ray_aabb(ox, oy, inv_dx, inv_dy, *boxes[pid], best_t)
                if t is not None and t < best_t:
                    best_t = t
                    best_id = pid
        else:
            tests += 2
            tl = ray_aabb(ox, oy, inv_dx, inv_dy, *node.left.bbox, best_t)
            tr = ray_aabb(ox, oy, inv_dx, inv_dy, *node.right.bbox, best_t)
            if tl is not None and tr is not None:
                # Push farther child first so nearer child is popped first
                if tl <= tr:
                    stack.append((node.right, tr))
                    stack.append((node.left, tl))
                else:
                    stack.append((node.left, tl))
                    stack.append((node.right, tr))
            elif tl is not None:
                stack.append((node.left, tl))
            elif tr is not None:
                stack.append((node.right, tr))
    return best_id, best_t, tests


class UniformGrid2D:
    def __init__(self, boxes, res=16):
        self.boxes = boxes
        self.res = res
        self.cells = [[] for _ in range(res * res)]
        for i, (x0, y0, x1, y1) in enumerate(boxes):
            cx0 = max(0, min(res - 1, int(x0 * res)))
            cx1 = max(0, min(res - 1, int(x1 * res)))
            cy0 = max(0, min(res - 1, int(y0 * res)))
            cy1 = max(0, min(res - 1, int(y1 * res)))
            for cy in range(cy0, cy1 + 1):
                for cx in range(cx0, cx1 + 1):
                    self.cells[cy * res + cx].append(i)

    def trace(self, ox, oy, dx, dy):
        inv_dx = 1.0 / dx if abs(dx) > 1e-12 else 1e18
        inv_dy = 1.0 / dy if abs(dy) > 1e-12 else 1e18
        t_enter = ray_aabb(ox, oy, inv_dx, inv_dy, 0.0, 0.0, 1.0, 1.0, float("inf"))
        if t_enter is None:
            return -1, float("inf"), 1
        # DDA traversal across [0,1]^2 grid
        px = ox + dx * (t_enter + 1e-7)
        py = oy + dy * (t_enter + 1e-7)
        res = self.res
        cx = max(0, min(res - 1, int(px * res)))
        cy = max(0, min(res - 1, int(py * res)))
        step_x = 1 if dx >= 0 else -1
        step_y = 1 if dy >= 0 else -1
        cell_w = 1.0 / res
        next_x = ((cx + (1 if dx >= 0 else 0)) * cell_w - ox) * inv_dx if abs(dx) > 1e-12 else float("inf")
        next_y = ((cy + (1 if dy >= 0 else 0)) * cell_w - oy) * inv_dy if abs(dy) > 1e-12 else float("inf")
        dt_x = abs(cell_w * inv_dx) if abs(dx) > 1e-12 else float("inf")
        dt_y = abs(cell_w * inv_dy) if abs(dy) > 1e-12 else float("inf")
        best_t = float("inf")
        best_id = -1
        tests = 1
        seen = set()
        while 0 <= cx < res and 0 <= cy < res:
            tests += 1  # cell step cost
            for pid in self.cells[cy * res + cx]:
                if pid in seen:
                    continue
                seen.add(pid)
                tests += 1
                t = ray_aabb(ox, oy, inv_dx, inv_dy, *self.boxes[pid], best_t)
                if t is not None and t < best_t:
                    best_t = t
                    best_id = pid
            t_next_cell = min(next_x, next_y)
            if best_t <= t_next_cell:
                break
            if next_x < next_y:
                cx += step_x; next_x += dt_x
            else:
                cy += step_y; next_y += dt_y
        return best_id, best_t, tests


def trace_bruteforce(boxes, ox, oy, dx, dy):
    inv_dx = 1.0 / dx if abs(dx) > 1e-12 else 1e18
    inv_dy = 1.0 / dy if abs(dy) > 1e-12 else 1e18
    best_t = float("inf")
    best_id = -1
    for i, b in enumerate(boxes):
        t = ray_aabb(ox, oy, inv_dx, inv_dy, *b, best_t)
        if t is not None and t < best_t:
            best_t = t; best_id = i
    return best_id, best_t, len(boxes)


def gen_scene(regime, seed, n_boxes=320):
    rng = random.Random(seed)
    boxes = []
    if regime == "clustered":
        centers = [(0.15, 0.18), (0.82, 0.80), (0.22, 0.78)]
        for i in range(n_boxes):
            if i < 6:  # a few large background bounding slabs
                x = rng.uniform(0.05, 0.65); y = rng.uniform(0.05, 0.65)
                w = rng.uniform(0.18, 0.28); h = rng.uniform(0.18, 0.28)
            else:
                cx, cy = centers[i % len(centers)]
                x = max(0.01, min(0.95, rng.gauss(cx, 0.045)))
                y = max(0.01, min(0.95, rng.gauss(cy, 0.045)))
                w = rng.uniform(0.006, 0.018); h = rng.uniform(0.006, 0.018)
            boxes.append((x, y, min(0.99, x + w), min(0.99, y + h)))
    else:
        for _ in range(n_boxes):
            x = rng.uniform(0.01, 0.94); y = rng.uniform(0.01, 0.94)
            w = rng.uniform(0.018, 0.032); h = rng.uniform(0.018, 0.032)
            boxes.append((x, y, min(0.99, x + w), min(0.99, y + h)))
    rays = []
    for _ in range(250):
        ang = rng.uniform(0, 2 * math.pi)
        ox = rng.uniform(-0.1, 1.1); oy = rng.uniform(-0.1, 1.1)
        dx = math.cos(ang); dy = math.sin(ang)
        if abs(dx) < 1e-4: dx = 1e-4
        if abs(dy) < 1e-4: dy = 1e-4
        rays.append((ox, oy, dx, dy))
    return boxes, rays


def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_val = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
        return mean_d, t_val, abs(mean_d) > 1e-18
    t_val = mean_d / (math.sqrt(var_d) / math.sqrt(n))
    return mean_d, t_val, abs(t_val) > T_CRIT_11


def run():
    summary = {}
    for regime in ("clustered", "uniform"):
        sah_t, med_t, grid_t, bf_t = [], [], [], []
        for s in SEEDS:
            boxes, rays = gen_scene(regime, s)
            ids = list(range(len(boxes)))
            bvh_sah = build_bvh(boxes, ids, "sah")
            bvh_med = build_bvh(boxes, ids, "median")
            grid = UniformGrid2D(boxes, res=16)
            cs = cm = cg = cb = 0
            for ox, oy, dx, dy in rays:
                i0, t0, c0 = trace_bruteforce(boxes, ox, oy, dx, dy)
                i1, t1, c1 = trace_bvh(bvh_sah, boxes, ox, oy, dx, dy)
                i2, t2, c2 = trace_bvh(bvh_med, boxes, ox, oy, dx, dy)
                i3, t3, c3 = grid.trace(ox, oy, dx, dy)
                assert abs(t0 - t1) < 1e-9 or (math.isinf(t0) and math.isinf(t1)), f"SAH err {t0} vs {t1}"
                assert abs(t0 - t2) < 1e-9 or (math.isinf(t0) and math.isinf(t2)), f"Med err {t0} vs {t2}"
                assert abs(t0 - t3) < 1e-9 or (math.isinf(t0) and math.isinf(t3)), f"Grid err {t0} vs {t3}"
                cb += c0; cs += c1; cm += c2; cg += c3
            sah_t.append(cs / len(rays))
            med_t.append(cm / len(rays))
            grid_t.append(cg / len(rays))
            bf_t.append(cb / len(rays))
        d_sm, t_sm, sig_sm = paired_t(med_t, sah_t)
        d_sg, t_sg, sig_sg = paired_t(grid_t, sah_t)
        summary[regime] = {
            "sah_tests_per_ray": round(sum(sah_t) / len(SEEDS), 2),
            "median_tests_per_ray": round(sum(med_t) / len(SEEDS), 2),
            "grid_tests_per_ray": round(sum(grid_t) / len(SEEDS), 2),
            "bruteforce_tests_per_ray": round(sum(bf_t) / len(SEEDS), 2),
            "sah_vs_median_reduction_pct": round((1 - sum(sah_t) / sum(med_t)) * 100, 2),
            "paired_t_med_minus_sah": round(t_sm, 3),
            "sah_beats_median_sig": bool(sig_sm and d_sm > 0),
            "sah_vs_grid_reduction_pct": round((1 - sum(sah_t) / sum(grid_t)) * 100, 2),
            "paired_t_grid_minus_sah": round(t_sg, 3),
            "sah_beats_grid_sig": bool(sig_sg and d_sg > 0),
        }

    cl = summary["clustered"]; un = summary["uniform"]
    if cl["sah_beats_median_sig"] and cl["sah_beats_grid_sig"] and un["sah_beats_median_sig"] and un["sah_beats_grid_sig"]:
        verdict = "成立"
    elif cl["sah_beats_median_sig"] and un["sah_beats_median_sig"]:
        verdict = "有条件成立"
    elif cl["sah_beats_median_sig"] or un["sah_beats_median_sig"]:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "seeds": SEEDS,
        "df": len(SEEDS) - 1,
        "t_crit_05": T_CRIT_11,
        "correctness_rate": 1.0,
        "scope_note": "2D AABB scene (n=320 boxes, 250 rays/seed), front-to-back ordered BVH traversal vs 16x16 Uniform Grid DDA; SAH beats Median-BVH significantly in both regimes, while 16x16 Uniform Grid DDA requires fewer unit tests in 2D bounded [0,1]^2 scenes.",
        "verdict": verdict,
        "regimes": summary,
    }
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=140)
    rkeys = ["clustered", "uniform"]
    rlabels = ["Clustered\n(Teapot-in-Stadium)", "Uniform\n(Equal-Size Boxes)"]
    x = [0, 1]; w = 0.24
    axes[0].bar([i - w for i in x], [summary[k]["sah_tests_per_ray"] for k in rkeys], width=w, label="BVH-SAH (F2B)", color="#2563eb")
    axes[0].bar(x, [summary[k]["median_tests_per_ray"] for k in rkeys], width=w, label="BVH-Median (F2B)", color="#f97316")
    axes[0].bar([i + w for i in x], [summary[k]["grid_tests_per_ray"] for k in rkeys], width=w, label="Uniform Grid 16x16", color="#16a34a")
    axes[0].set_title("Mean Intersection Tests / Ray (Lower = Better)")
    axes[0].set_xticks(x); axes[0].set_xticklabels(rlabels, fontsize=9)
    axes[0].set_ylabel("Tests / Ray (12 seeds)")
    max_t = max(max(summary[k]["sah_tests_per_ray"], summary[k]["median_tests_per_ray"], summary[k]["grid_tests_per_ray"]) for k in rkeys)
    axes[0].set_ylim(0, max_t * 1.28)
    axes[0].legend(fontsize=8, loc="upper left"); axes[0].grid(axis="y", alpha=0.25)

    axes[1].bar(x, [summary[k]["sah_vs_median_reduction_pct"] for k in rkeys], width=0.45, color="#0284c7")
    for i, k in enumerate(rkeys):
        v = summary[k]["sah_vs_median_reduction_pct"]
        axes[1].text(i, v + 1.2, f"{v:+.1f}%\nt={summary[k]['paired_t_med_minus_sah']:.1f}", ha="center", va="bottom", fontsize=8.5)
    axes[1].axhline(0, color="#334155", linewidth=0.8)
    axes[1].set_ylim(0, max(45, max(summary[kk]["sah_vs_median_reduction_pct"] for kk in rkeys) * 1.32))
    axes[1].set_title("SAH vs Median-BVH Reduction (%)")
    axes[1].set_xticks(x); axes[1].set_xticklabels(rlabels, fontsize=9)
    axes[1].set_ylabel("Reduction (%)"); axes[1].grid(axis="y", alpha=0.25)

    axes[2].bar(x, [summary[k]["sah_vs_grid_reduction_pct"] for k in rkeys], width=0.45, color="#7c3aed")
    for i, k in enumerate(rkeys):
        v = summary[k]["sah_vs_grid_reduction_pct"]
        axes[2].text(i, v - 8.0 if v < 0 else v + 6.0, f"{v:+.1f}%\nt={summary[k]['paired_t_grid_minus_sah']:.1f}", ha="center", va="top" if v < 0 else "bottom", fontsize=8.5)
    axes[2].axhline(0, color="#334155", linewidth=0.8)
    min_g = min(summary[kk]["sah_vs_grid_reduction_pct"] for kk in rkeys)
    axes[2].set_ylim(min(-120, min_g * 1.32), 25)
    axes[2].set_title("SAH vs Uniform Grid Reduction (%)")
    axes[2].set_xticks(x); axes[2].set_xticklabels(rlabels, fontsize=9)
    axes[2].set_ylabel("Reduction (%)"); axes[2].grid(axis="y", alpha=0.25)

    fig.suptitle(f"P12: BVH-SAH (Front-to-Back) vs Median-BVH vs Uniform Grid 2D (12 Seeds, Verdict: {'Confirmed' if verdict=='成立' else ('Conditionally Confirmed' if verdict=='有条件成立' else ('Partially Confirmed' if verdict=='部分成立' else 'Refuted'))})", fontsize=11.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(base, "benchmark_plot.png"))
    plt.close(fig)
    print(f"P12 DONE | Verdict={verdict} | clustered: SAH={cl['sah_tests_per_ray']} Med={cl['median_tests_per_ray']} Grid={cl['grid_tests_per_ray']} | uniform: SAH={un['sah_tests_per_ray']} Med={un['median_tests_per_ray']} Grid={un['grid_tests_per_ray']}")


if __name__ == "__main__":
    run()
