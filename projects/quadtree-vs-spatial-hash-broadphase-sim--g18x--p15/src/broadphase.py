"""2D Broad-Phase AABB Collision Detection (V2 — Auto-Expanding Quadtree & AABB Validation)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Set, Tuple


@dataclass(frozen=True)
class AABB:
    idx: int
    x0: float
    y0: float
    x1: float
    y1: float

    def __post_init__(self) -> None:
        if self.x0 > self.x1 or self.y0 > self.y1:
            raise ValueError(f"Inverted AABB: {self}")

    def overlaps(self, o: "AABB") -> bool:
        return not (self.x1 < o.x0 or o.x1 < self.x0 or self.y1 < o.y0 or o.y1 < self.y0)


def pairs_bruteforce(boxes: List[AABB]) -> Set[Tuple[int, int]]:
    out: Set[Tuple[int, int]] = set()
    for i in range(len(boxes)):
        bi = boxes[i]
        for j in range(i + 1, len(boxes)):
            if bi.overlaps(boxes[j]):
                out.add((min(bi.idx, boxes[j].idx), max(bi.idx, boxes[j].idx)))
    return out


def pairs_sweep_and_prune(boxes: List[AABB]) -> Set[Tuple[int, int]]:
    sorted_b = sorted(boxes, key=lambda b: b.x0)
    out: Set[Tuple[int, int]] = set()
    active: List[AABB] = []
    for b in sorted_b:
        active = [a for a in active if a.x1 >= b.x0]
        for a in active:
            if not (a.y1 < b.y0 or b.y1 < a.y0):
                out.add((min(a.idx, b.idx), max(a.idx, b.idx)))
        active.append(b)
    return out


def pairs_spatial_hash(boxes: List[AABB], cell_size: float = 0.1) -> Set[Tuple[int, int]]:
    if cell_size <= 0:
        raise ValueError("cell_size must be positive")
    grid: Dict[Tuple[int, int], List[AABB]] = {}
    for b in boxes:
        for gx in range(int(b.x0 // cell_size), int(b.x1 // cell_size) + 1):
            for gy in range(int(b.y0 // cell_size), int(b.y1 // cell_size) + 1):
                grid.setdefault((gx, gy), []).append(b)
    out: Set[Tuple[int, int]] = set()
    for cb in grid.values():
        for i in range(len(cb)):
            for j in range(i + 1, len(cb)):
                if cb[i].overlaps(cb[j]):
                    out.add((min(cb[i].idx, cb[j].idx), max(cb[i].idx, cb[j].idx)))
    return out


def _rect_overlap(bounds, b: AABB) -> bool:
    x0, y0, x1, y1 = bounds
    return not (x1 < b.x0 or b.x1 < x0 or y1 < b.y0 or b.y1 < y0)


class _QTNode:
    def __init__(self, x0: float, y0: float, x1: float, y1: float, depth: int = 0) -> None:
        self.bounds = (x0, y0, x1, y1)
        self.depth = depth
        self.items: List[AABB] = []
        self.children: List["_QTNode"] | None = None

    def insert(self, b: AABB, cap: int = 8, max_depth: int = 7) -> None:
        if self.children is not None:
            for ch in self.children:
                if _rect_overlap(ch.bounds, b):
                    ch.insert(b, cap, max_depth)
            return
        self.items.append(b)
        if len(self.items) > cap and self.depth < max_depth:
            x0, y0, x1, y1 = self.bounds
            mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            self.children = [
                _QTNode(x0, y0, mx, my, self.depth + 1),
                _QTNode(mx, y0, x1, my, self.depth + 1),
                _QTNode(x0, my, mx, y1, self.depth + 1),
                _QTNode(mx, my, x1, y1, self.depth + 1),
            ]
            old = self.items
            self.items = []
            for it in old:
                for ch in self.children:
                    if _rect_overlap(ch.bounds, it):
                        ch.insert(it, cap, max_depth)

    def collect_pairs(self, out: Set[Tuple[int, int]]) -> None:
        if self.children is not None:
            for ch in self.children:
                ch.collect_pairs(out)
        else:
            for i in range(len(self.items)):
                for j in range(i + 1, len(self.items)):
                    if self.items[i].overlaps(self.items[j]):
                        out.add((min(self.items[i].idx, self.items[j].idx), max(self.items[i].idx, self.items[j].idx)))


def pairs_quadtree(boxes: List[AABB], bounds=None) -> Set[Tuple[int, int]]:
    if not boxes:
        return set()
    bx0 = min(b.x0 for b in boxes)
    by0 = min(b.y0 for b in boxes)
    bx1 = max(b.x1 for b in boxes)
    by1 = max(b.y1 for b in boxes)
    if bounds is not None:
        bx0, by0 = min(bx0, bounds[0]), min(by0, bounds[1])
        bx1, by1 = max(bx1, bounds[2]), max(by1, bounds[3])
    root = _QTNode(bx0 - 1e-9, by0 - 1e-9, bx1 + 1e-9, by1 + 1e-9)
    for b in boxes:
        root.insert(b)
    out: Set[Tuple[int, int]] = set()
    root.collect_pairs(out)
    return out
