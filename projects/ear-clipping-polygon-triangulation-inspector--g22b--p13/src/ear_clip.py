"""Simple Polygon Ear-Clipping Triangulation V2 (degeneracy & duplicate-vertex guarded)."""

def signed_area(pts: list[tuple[float, float]]) -> float:
    n = len(pts)
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))

def _cross(o, a, b) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

def _point_in_tri(p, a, b, c) -> bool:
    c1, c2, c3 = _cross(a, b, p), _cross(b, c, p), _cross(c, a, p)
    return (c1 >= -1e-9 and c2 >= -1e-9 and c3 >= -1e-9)

def triangulate_ear_clipping(pts: list[tuple[float, float]]) -> list[tuple[int, int, int]]:
    # Deduplicate consecutive identical vertices
    clean = []
    for p in pts:
        if not clean or (abs(p[0] - clean[-1][0]) > 1e-12 or abs(p[1] - clean[-1][1]) > 1e-12):
            clean.append(p)
    if len(clean) >= 2 and abs(clean[0][0] - clean[-1][0]) <= 1e-12 and abs(clean[0][1] - clean[-1][1]) <= 1e-12:
        clean.pop()
    if len(clean) < 3:
        raise ValueError("Polygon needs at least 3 distinct vertices")
    area = signed_area(clean)
    if abs(area) <= 1e-9:
        raise ValueError("Degenerate zero-area / collinear polygon")
    idxs = list(range(len(clean)))
    if area < 0:
        idxs.reverse()
    tris = []
    guard = 0
    while len(idxs) > 3:
        guard += 1
        if guard > len(clean) * len(clean) + 10:
            raise ValueError("Failed to find ear (self-intersecting or degenerate)")
        found = False
        m = len(idxs)
        for i in range(m):
            a_i, b_i, c_i = idxs[(i - 1) % m], idxs[i], idxs[(i + 1) % m]
            a, b, c = clean[a_i], clean[b_i], clean[c_i]
            if _cross(a, b, c) <= 1e-9:
                continue
            if any(_point_in_tri(clean[k], a, b, c) for k in idxs if k not in (a_i, b_i, c_i)):
                continue
            tris.append((a_i, b_i, c_i))
            idxs.pop(i)
            found = True
            break
        if not found:
            raise ValueError("No valid ear found")
    tris.append((idxs[0], idxs[1], idxs[2]))
    return tris
