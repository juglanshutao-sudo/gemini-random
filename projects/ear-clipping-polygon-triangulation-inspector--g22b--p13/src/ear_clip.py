"""Simple polygon O(n^2) ear-clipping triangulation & area conservation."""

from __future__ import annotations


def polygon_signed_area(pts: list[tuple[float, float]]) -> float:
    n = len(pts)
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))


def _cross(a, b, c) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _point_in_tri(p, a, b, c) -> bool:
    c1 = _cross(a, b, p)
    c2 = _cross(b, c, p)
    c3 = _cross(c, a, p)
    return (c1 >= -1e-12 and c2 >= -1e-12 and c3 >= -1e-12) or (c1 <= 1e-12 and c2 <= 1e-12 and c3 <= 1e-12)


def ear_clip_triangulate(pts: list[tuple[float, float]]) -> list[tuple[int, int, int]]:
    n = len(pts)
    if n < 3:
        raise ValueError("Polygon requires >= 3 vertices")
    idxs = list(range(n))
    if polygon_signed_area(pts) < 0:
        idxs.reverse()
    tris: list[tuple[int, int, int]] = []
    guard = 0
    while len(idxs) > 3 and guard < n * n:
        guard += 1
        m = len(idxs)
        clipped = False
        for i in range(m):
            ia, ib, ic = idxs[(i - 1) % m], idxs[i], idxs[(i + 1) % m]
            a, b, c = pts[ia], pts[ib], pts[ic]
            if _cross(a, b, c) <= 1e-12:
                continue
            if any(_point_in_tri(pts[j], a, b, c) for j in idxs if j not in (ia, ib, ic)):
                continue
            tris.append((ia, ib, ic))
            idxs.pop(i)
            clipped = True
            break
        if not clipped:
            raise ValueError("Failed to find ear (self-intersecting or degenerate polygon)")
    tris.append((idxs[0], idxs[1], idxs[2]))
    return tris
