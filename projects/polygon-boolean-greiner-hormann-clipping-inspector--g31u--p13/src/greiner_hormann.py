from dataclasses import dataclass
from typing import List, Optional, Tuple

Point = Tuple[float, float]


@dataclass
class Vertex:
    x: float
    y: float
    intersect: bool = False
    entry: bool = False
    alpha: float = 0.0
    neighbor: Optional["Vertex"] = None
    next: Optional["Vertex"] = None
    prev: Optional["Vertex"] = None
    visited: bool = False


def polygon_area(pts: List[Point]) -> float:
    n = len(pts)
    if n < 3:
        return 0.0
    acc = 0.0
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        acc += x1 * y2 - x2 * y1
    return 0.5 * abs(acc)


def _point_on_segment(pt: Point, a: Point, b: Point, eps: float = 1e-9) -> bool:
    cross = abs((pt[0] - a[0]) * (b[1] - a[1]) - (pt[1] - a[1]) * (b[0] - a[0]))
    if cross > eps * max(1.0, abs(b[0] - a[0]) + abs(b[1] - a[1])):
        return False
    return (
        min(a[0], b[0]) - eps <= pt[0] <= max(a[0], b[0]) + eps
        and min(a[1], b[1]) - eps <= pt[1] <= max(a[1], b[1]) + eps
    )


def point_in_polygon(pt: Point, poly: List[Point]) -> bool:
    x, y = pt
    n = len(poly)
    for i in range(n):
        if _point_on_segment(pt, poly[i], poly[(i + 1) % n]):
            return True
    inside = False
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xin:
                inside = not inside
    return inside


def _seg_intersect(a1: Point, a2: Point, b1: Point, b2: Point) -> Optional[Tuple[float, float, float, float]]:
    dx1, dy1 = a2[0] - a1[0], a2[1] - a1[1]
    dx2, dy2 = b2[0] - b1[0], b2[1] - b1[1]
    denom = dx1 * dy2 - dy1 * dx2
    if abs(denom) < 1e-12:
        return None
    t = ((b1[0] - a1[0]) * dy2 - (b1[1] - a1[1]) * dx2) / denom
    u = ((b1[0] - a1[0]) * dy1 - (b1[1] - a1[1]) * dx1) / denom
    if 1e-11 < t < 1.0 - 1e-11 and 1e-11 < u < 1.0 - 1e-11:
        return (a1[0] + t * dx1, a1[1] + t * dy1, t, u)
    return None


def _has_degeneracy(subj: List[Point], clip: List[Point]) -> bool:
    """Detect collinear/vertex-on-edge degeneracies requiring symbolic micro-perturbation."""
    for p in subj:
        for j in range(len(clip)):
            if _point_on_segment(p, clip[j], clip[(j + 1) % len(clip)], eps=1e-7):
                return True
    for p in clip:
        for i in range(len(subj)):
            if _point_on_segment(p, subj[i], subj[(i + 1) % len(subj)], eps=1e-7):
                return True
    return False


def _build_ring(pts: List[Point]) -> List[Vertex]:
    verts = [Vertex(x, y) for x, y in pts]
    n = len(verts)
    for i in range(n):
        verts[i].next = verts[(i + 1) % n]
        verts[i].prev = verts[(i - 1) % n]
    return verts


def _insert_between(start: Vertex, end: Vertex, node: Vertex) -> None:
    cur = start
    while cur.next is not end and cur.next is not None and cur.next.intersect and cur.next.alpha < node.alpha:
        cur = cur.next
    nxt = cur.next
    cur.next = node
    node.prev = cur
    node.next = nxt
    if nxt is not None:
        nxt.prev = node


def _clip_core(subj: List[Point], clip: List[Point], op: str) -> List[List[Point]]:
    sv = _build_ring(subj)
    cv = _build_ring(clip)
    has_ix = False
    for i, a1 in enumerate(sv):
        a2 = sv[(i + 1) % len(sv)]
        for j, b1 in enumerate(cv):
            b2 = cv[(j + 1) % len(cv)]
            res = _seg_intersect((a1.x, a1.y), (a2.x, a2.y), (b1.x, b1.y), (b2.x, b2.y))
            if res is not None:
                has_ix = True
                ix, iy, t, u = res
                i1 = Vertex(ix, iy, intersect=True, alpha=t)
                i2 = Vertex(ix, iy, intersect=True, alpha=u)
                i1.neighbor = i2
                i2.neighbor = i1
                _insert_between(a1, a2, i1)
                _insert_between(b1, b2, i2)

    if not has_ix:
        s_in_c = point_in_polygon(subj[0], clip)
        c_in_s = point_in_polygon(clip[0], subj)
        if op == "intersection":
            return [subj] if s_in_c else ([clip] if c_in_s else [])
        if op == "union":
            return [clip] if s_in_c else ([subj] if c_in_s else [subj, clip])
        return [] if s_in_c else [subj]

    def mark(head: Vertex, other_poly: List[Point], invert: bool):
        status = point_in_polygon((head.x, head.y), other_poly)
        if invert:
            status = not status
        cur = head
        while True:
            if cur.intersect:
                cur.entry = not status
                status = not status
            cur = cur.next
            if cur is head:
                break

    mark(sv[0], clip, op == "union")
    mark(cv[0], subj, op in ("union", "difference"))

    out_polys: List[List[Point]] = []
    cur = sv[0]
    while True:
        if cur.intersect and not cur.visited:
            poly: List[Point] = []
            node = cur
            while not node.visited:
                node.visited = True
                if node.neighbor:
                    node.neighbor.visited = True
                poly.append((node.x, node.y))
                forward = node.entry
                node = node.next if forward else node.prev
                while not node.intersect:
                    poly.append((node.x, node.y))
                    node = node.next if forward else node.prev
                node = node.neighbor
            if len(poly) >= 3:
                out_polys.append(poly)
        cur = cur.next
        if cur is sv[0]:
            break
    return out_polys


def greiner_hormann(subj: List[Point], clip: List[Point], op: str = "intersection") -> List[List[Point]]:
    """V2 fix (R5 #10-11): deterministic micro-perturbation on collinear/vertex-on-edge degeneracies."""
    if op not in ("intersection", "union", "difference"):
        raise ValueError("op must be intersection|union|difference")
    if _has_degeneracy(subj, clip):
        # Deterministic micro-perturbation breaks ties cleanly without altering macroscopic area
        clip_p = [(x + 1.37e-7 * (1 + (i % 3)), y - 1.91e-7 * (1 + (i % 2))) for i, (x, y) in enumerate(clip)]
        return _clip_core(subj, clip_p, op)
    return _clip_core(subj, clip, op)

clip_polygons = greiner_hormann
