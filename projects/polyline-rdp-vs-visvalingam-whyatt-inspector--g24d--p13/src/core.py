import heapq, math
from typing import List, Tuple

Point = Tuple[float, float]


def point_segment_distance(p: Point, a: Point, b: Point) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    if dx == 0.0 and dy == 0.0:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))


def simplify_rdp(pts: List[Point], epsilon: float) -> List[Point]:
    if len(pts) <= 2:
        return list(pts)
    max_d = -1.0
    idx = 0
    for i in range(1, len(pts) - 1):
        d = point_segment_distance(pts[i], pts[0], pts[-1])
        if d > max_d:
            max_d = d
            idx = i
    if max_d > epsilon:
        left = simplify_rdp(pts[: idx + 1], epsilon)
        right = simplify_rdp(pts[idx:], epsilon)
        return left[:-1] + right
    return [pts[0], pts[-1]]


def triangle_area(a: Point, b: Point, c: Point) -> float:
    return 0.5 * abs((a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1])))


def simplify_visvalingam_whyatt(pts: List[Point], min_area: float) -> List[Point]:
    n = len(pts)
    if n <= 2:
        return list(pts)
    prev_i = [i - 1 for i in range(n)]
    next_i = [i + 1 for i in range(n)]
    next_i[-1] = -1
    removed = [False] * n
    eff_area = [float("inf")] * n
    heap = []
    for i in range(1, n - 1):
        a = triangle_area(pts[i - 1], pts[i], pts[i + 1])
        eff_area[i] = a
        heapq.heappush(heap, (a, i))

    max_removed = 0.0
    while heap:
        a, i = heapq.heappop(heap)
        if removed[i] or abs(a - eff_area[i]) > 1e-12:
            continue
        # Visvalingam-Whyatt monotonic effective area rule
        if a < max_removed:
            a = max_removed
        else:
            max_removed = a
        eff_area[i] = a
        if a >= min_area:
            break
        removed[i] = True
        p, q = prev_i[i], next_i[i]
        if p != -1:
            next_i[p] = q
        if q != -1:
            prev_i[q] = p
        if p > 0 and q != -1 and not removed[p]:
            na = triangle_area(pts[prev_i[p]], pts[p], pts[q])
            eff_area[p] = max(na, max_removed)
            heapq.heappush(heap, (eff_area[p], p))
        if q != -1 and next_i[q] != -1 and p != -1 and not removed[q]:
            na = triangle_area(pts[p], pts[q], pts[next_i[q]])
            eff_area[q] = max(na, max_removed)
            heapq.heappush(heap, (eff_area[q], q))

    return [pts[i] for i in range(n) if not removed[i]]


def hausdorff_to_polyline(orig: List[Point], simp: List[Point]) -> float:
    max_d = 0.0
    for p in orig:
        best = min(point_segment_distance(p, simp[i], simp[i + 1]) for i in range(len(simp) - 1))
        if best > max_d:
            max_d = best
    return max_d
