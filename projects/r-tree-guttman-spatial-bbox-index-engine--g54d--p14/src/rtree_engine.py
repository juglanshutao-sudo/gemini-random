"""Guttman R-Tree 2D Spatial Index with Quadratic Split, Range Overlap & Branch-and-Bound k-NN."""
from __future__ import annotations
import heapq
import json
import math
import os
import random
import time
from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class BBox:
    x0: float
    y0: float
    x1: float
    y1: float

    def area(self) -> float:
        return max(0.0, self.x1 - self.x0) * max(0.0, self.y1 - self.y0)

    def union(self, other: "BBox") -> "BBox":
        return BBox(min(self.x0, other.x0), min(self.y0, other.y0), max(self.x1, other.x1), max(self.y1, other.y1))

    def intersects(self, other: "BBox") -> bool:
        return not (self.x1 < other.x0 or other.x1 < self.x0 or self.y1 < other.y0 or other.y1 < self.y0)

    def min_dist_sq(self, px: float, py: float) -> float:
        dx = 0.0 if self.x0 <= px <= self.x1 else min(abs(px - self.x0), abs(px - self.x1))
        dy = 0.0 if self.y0 <= py <= self.y1 else min(abs(py - self.y0), abs(py - self.y1))
        return dx * dx + dy * dy


class RTreeNode:
    def __init__(self, leaf: bool = True):
        self.leaf = leaf
        self.entries: List[Tuple[BBox, object]] = []

    def mbr(self) -> BBox:
        b = self.entries[0][0]
        for box, _ in self.entries[1:]:
            b = b.union(box)
        return b


class RTree:
    def __init__(self, max_entries: int = 8, min_entries: int = 3):
        self.M = max_entries
        self.m = min_entries
        self.root = RTreeNode(leaf=True)
        self.size = 0

    def insert(self, box: BBox, item_id: int) -> None:
        split = self._insert(self.root, box, item_id)
        self.size += 1
        if split is not None:
            new_root = RTreeNode(leaf=False)
            new_root.entries = [(self.root.mbr(), self.root), (split.mbr(), split)]
            self.root = new_root

    def _insert(self, node: RTreeNode, box: BBox, item_id: int) -> Optional[RTreeNode]:
        if node.leaf:
            node.entries.append((box, item_id))
        else:
            best_idx = min(
                range(len(node.entries)),
                key=lambda i: (node.entries[i][0].union(box).area() - node.entries[i][0].area(), node.entries[i][0].area()),
            )
            child: RTreeNode = node.entries[best_idx][1]  # type: ignore[assignment]
            split = self._insert(child, box, item_id)
            node.entries[best_idx] = (child.mbr(), child)
            if split is not None:
                node.entries.append((split.mbr(), split))
        if len(node.entries) > self.M:
            return self._quadratic_split(node)
        return None

    def _quadratic_split(self, node: RTreeNode) -> RTreeNode:
        entries = list(node.entries)
        # Pick seeds with maximum dead-space waste
        best_waste = -1.0
        s1, s2 = 0, 1
        for i in range(len(entries)):
            for j in range(i + 1, len(entries)):
                waste = entries[i][0].union(entries[j][0]).area() - entries[i][0].area() - entries[j][0].area()
                if waste > best_waste:
                    best_waste, s1, s2 = waste, i, j
        g1 = [entries[s1]]
        g2 = [entries[s2]]
        b1, b2 = entries[s1][0], entries[s2][0]
        rem = [entries[k] for k in range(len(entries)) if k not in (s1, s2)]
        while rem:
            if len(g1) + len(rem) == self.m:
                g1.extend(rem)
                break
            if len(g2) + len(rem) == self.m:
                g2.extend(rem)
                break
            # Pick next with maximum enlargement difference
            best_idx, best_diff = 0, -1.0
            for idx, (eb, _) in enumerate(rem):
                d1 = b1.union(eb).area() - b1.area()
                d2 = b2.union(eb).area() - b2.area()
                diff = abs(d1 - d2)
                if diff > best_diff:
                    best_diff, best_idx = diff, idx
            entry = rem.pop(best_idx)
            d1 = b1.union(entry[0]).area() - b1.area()
            d2 = b2.union(entry[0]).area() - b2.area()
            if (d1 < d2) or (d1 == d2 and b1.area() < b2.area()) or (d1 == d2 and b1.area() == b2.area() and len(g1) <= len(g2)):
                g1.append(entry)
                b1 = b1.union(entry[0])
            else:
                g2.append(entry)
                b2 = b2.union(entry[0])
        node.entries = g1
        sibling = RTreeNode(leaf=node.leaf)
        sibling.entries = g2
        return sibling

    def range_query(self, query: BBox) -> List[int]:
        out: List[int] = []
        stack = [self.root]
        while stack:
            node = stack.pop()
            for box, payload in node.entries:
                if box.intersects(query):
                    if node.leaf:
                        out.append(payload)  # type: ignore[arg-type]
                    else:
                        stack.append(payload)  # type: ignore[arg-type]
        return out

    def knn(self, px: float, py: float, k: int) -> List[Tuple[float, int]]:
        if self.size == 0 or k <= 0:
            return []
        pq: List[Tuple[float, int, int, object]] = []
        seq = 0
        heapq.heappush(pq, (self.root.mbr().min_dist_sq(px, py), 0, seq, self.root))
        out: List[Tuple[float, int]] = []
        while pq and len(out) < k:
            dist_sq, is_item, _, obj = heapq.heappop(pq)
            if is_item:
                out.append((math.sqrt(dist_sq), obj))  # type: ignore[arg-type]
            else:
                node: RTreeNode = obj  # type: ignore[assignment]
                for box, payload in node.entries:
                    seq += 1
                    d2 = box.min_dist_sq(px, py)
                    heapq.heappush(pq, (d2, 1 if node.leaf else 0, seq, payload))
        return out


def run_benchmark(out_dir: str) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    rng = random.Random(42)
    n = 2500
    boxes = []
    tree = RTree(max_entries=10, min_entries=4)
    for i in range(n):
        x, y = rng.uniform(0, 100), rng.uniform(0, 100)
        w, h = rng.uniform(0.3, 2.0), rng.uniform(0.3, 2.0)
        b = BBox(x, y, x + w, y + h)
        boxes.append((b, i))
        tree.insert(b, i)

    queries = [BBox(rng.uniform(0, 90), rng.uniform(0, 90), 0, 0) for _ in range(200)]
    queries = [BBox(q.x0, q.y0, q.x0 + 6.0, q.y0 + 6.0) for q in queries]

    t0 = time.perf_counter()
    rt_hits = [len(tree.range_query(q)) for q in queries]
    rt_ms = (time.perf_counter() - t0) * 1000.0

    t0 = time.perf_counter()
    lin_hits = [sum(1 for b, _ in boxes if b.intersects(q)) for q in queries]
    lin_ms = (time.perf_counter() - t0) * 1000.0
    assert rt_hits == lin_hits

    # Visualize top-level MBRs + sample query
    fig, ax = plt.subplots(figsize=(6.2, 5.4), dpi=140)
    for b, _ in boxes[:400]:
        ax.add_patch(Rectangle((b.x0, b.y0), b.x1 - b.x0, b.y1 - b.y0, facecolor="#93c5fd", edgecolor="#3b82f6", alpha=0.35, lw=0.5))
    for mb, _ in tree.root.entries:
        ax.add_patch(Rectangle((mb.x0, mb.y0), mb.x1 - mb.x0, mb.y1 - mb.y0, facecolor="none", edgecolor="#dc2626", lw=1.8))
    q0 = queries[0]
    ax.add_patch(Rectangle((q0.x0, q0.y0), q0.x1 - q0.x0, q0.y1 - q0.y0, facecolor="#fde047", edgecolor="#ca8a04", alpha=0.45, lw=2.0))
    ax.set_xlim(-2, 104)
    ax.set_ylim(-2, 104)
    ax.set_title(f"Guttman R-Tree MBRs (N={n}, 200 Queries: {rt_ms:.1f}ms vs {lin_ms:.1f}ms)", fontsize=10)
    ax.set_xlabel("X")
    ax.set_ylabel("Y")
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "output.png"))
    plt.close(fig)

    summary = {"n_boxes": n, "queries": len(queries), "rtree_ms": round(rt_ms, 2), "linear_ms": round(lin_ms, 2), "speedup": round(lin_ms / max(rt_ms, 1e-4), 2)}
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(json.dumps(run_benchmark(out), indent=2))
