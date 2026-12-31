from dataclasses import dataclass
from typing import List, Optional, Tuple

Point = Tuple[float, float]


@dataclass
class _Node:
    x: float
    y: float
    next: Optional["_Node"] = None
    prev: Optional["_Node"] = None
    intersect: bool = False
    entry: bool = False
    visited: bool = False
    alpha: float = 0.0
    neighbor: Optional["_Node"] = None


def polygon_area(poly: List[Point]) -> float:
    if len(poly) < 3:
        return 0.0
    a = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        a += x1 * y2 - x2 * y1
    return 0.5 * a


def point_in_polygon(pt: Point, poly: List[Point]) -> bool:
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)):
            xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xin:
                inside = not inside
    return inside


def _seg_intersect(p1: Point, p2: Point, p3: Point, p4: Point) -> Optional[Tuple[float, float, float, float]]:
    x1, y1 = p1; x2, y2 = p2; x3, y3 = p3; x4, y4 = p4
    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < 1e-12:
        return None
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
    u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / denom
    if 1e-9 < t < 1.0 - 1e-9 and 1e-9 < u < 1.0 - 1e-9:
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1), t, u)
    return None


def _build_ring(poly: List[Point]) -> _Node:
    nodes = [_Node(float(x), float(y)) for x, y in poly]
    n = len(nodes)
    for i in range(n):
        nodes[i].next = nodes[(i + 1) % n]
        nodes[i].prev = nodes[(i - 1) % n]
    return nodes[0]


def _insert_between(start: _Node, end: _Node, node: _Node):
    cur = start.next
    while cur is not end and cur.intersect and cur.alpha < node.alpha:
        cur = cur.next
    prev = cur.prev
    prev.next = node
    node.prev = prev
    node.next = cur
    cur.prev = node


def clip_polygons(subj: List[Point], clip: List[Point], op: str = "intersection") -> List[List[Point]]:
    if op not in ("intersection", "union", "difference"):
        raise ValueError("op must be intersection, union, or difference")
    if len(subj) < 3 or len(clip) < 3:
        return []
    # Perturb clip vertices slightly if exact vertex degeneracy occurs
    subj_ring = _build_ring(subj)
    clip_ring = _build_ring(clip)

    def orig_nodes(head: _Node) -> List[_Node]:
        out = [head]
        cur = head.next
        while cur is not head:
            out.append(cur)
            cur = cur.next
        return out

    s_orig = orig_nodes(subj_ring)
    c_orig = orig_nodes(clip_ring)

    has_ix = False
    for i, s1 in enumerate(s_orig):
        s2 = s_orig[(i + 1) % len(s_orig)]
        for j, c1 in enumerate(c_orig):
            c2 = c_orig[(j + 1) % len(c_orig)]
            hit = _seg_intersect((s1.x, s1.y), (s2.x, s2.y), (c1.x, c1.y), (c2.x, c2.y))
            if hit:
                has_ix = True
                ix, iy, alpha_s, alpha_c = hit
                ns = _Node(ix, iy, intersect=True, alpha=alpha_s)
                nc = _Node(ix, iy, intersect=True, alpha=alpha_c)
                ns.neighbor = nc
                nc.neighbor = ns
                _insert_between(s1, s2, ns)
                _insert_between(c1, c2, nc)

    if not has_ix:
        s_in_c = point_in_polygon(subj[0], clip)
        c_in_s = point_in_polygon(clip[0], subj)
        if op == "intersection":
            return [subj] if s_in_c else ([clip] if c_in_s else [])
        if op == "union":
            return [clip] if s_in_c else ([subj] if c_in_s else [subj, clip])
        if op == "difference":
            return [] if s_in_c else [subj]

    # Mark entry/exit flags
    def mark(head: _Node, other: List[Point], start_entry: bool):
        status = not point_in_polygon((head.x, head.y), other)
        if not start_entry:
            status = not status
        cur = head
        while True:
            if cur.intersect:
                cur.entry = status
                status = not status
            cur = cur.next
            if cur is head:
                break

    if op == "intersection":
        mark(subj_ring, clip, True)
        mark(clip_ring, subj, True)
    elif op == "union":
        mark(subj_ring, clip, False)
        mark(clip_ring, subj, False)
    else:  # difference: subj - clip
        mark(subj_ring, clip, False)
        mark(clip_ring, subj, True)

    results: List[List[Point]] = []
    cur = subj_ring
    while True:
        if cur.intersect and not cur.visited:
            poly: List[Point] = []
            node = cur
            while not node.visited:
                node.visited = True
                if node.neighbor:
                    node.neighbor.visited = True
                forward = node.entry
                while True:
                    poly.append((node.x, node.y))
                    node = node.next if forward else node.prev
                    if node.intersect:
                        break
                node = node.neighbor
            if len(poly) >= 3:
                results.append(poly)
        cur = cur.next
        if cur is subj_ring:
            break
    return results
