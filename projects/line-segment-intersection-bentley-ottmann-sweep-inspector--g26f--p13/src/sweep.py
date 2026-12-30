"""Robust Bentley-Ottmann sweep-line segment intersection handling vertical, multi-way & collinear degeneracies."""
from __future__ import annotations
import heapq
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Set, Tuple

EPS = 1e-9


@dataclass(frozen=True)
class Segment:
    sid: int
    x1: float
    y1: float
    x2: float
    y2: float

    def normalized(self) -> "Segment":
        if (self.x1, self.y1) <= (self.x2, self.y2):
            return self
        return Segment(self.sid, self.x2, self.y2, self.x1, self.y1)

    @property
    def is_vertical(self) -> bool:
        return abs(self.x2 - self.x1) < EPS

    def y_at(self, x: float) -> float:
        if self.is_vertical:
            return min(self.y1, self.y2)
        t = (x - self.x1) / (self.x2 - self.x1)
        return self.y1 + t * (self.y2 - self.y1)


def segment_intersection(a: Segment, b: Segment) -> Optional[Tuple[float, float]]:
    """Compute exact intersection point of two segments (including collinear overlap midpoint), or None."""
    x1, y1, x2, y2 = a.x1, a.y1, a.x2, a.y2
    x3, y3, x4, y4 = b.x1, b.y1, b.x2, b.y2
    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < EPS:
        # Check collinearity via cross product (b.p1 - a.p1) x (a.p2 - a.p1)
        cross = (x3 - x1) * (y2 - y1) - (y3 - y1) * (x2 - x1)
        if abs(cross) > EPS * max(1.0, abs(x2 - x1) + abs(y2 - y1)):
            return None
        # Overlap interval on x (or y if vertical)
        ax_lo, ax_hi = min(x1, x2), max(x1, x2)
        bx_lo, bx_hi = min(x3, x4), max(x3, x4)
        ay_lo, ay_hi = min(y1, y2), max(y1, y2)
        by_lo, by_hi = min(y3, y4), max(y3, y4)
        ox_lo, ox_hi = max(ax_lo, bx_lo), min(ax_hi, bx_hi)
        oy_lo, oy_hi = max(ay_lo, by_lo), min(ay_hi, by_hi)
        if ox_lo <= ox_hi + EPS and oy_lo <= oy_hi + EPS:
            return (0.5 * (ox_lo + ox_hi), 0.5 * (oy_lo + oy_hi))
        return None
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
    u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / denom
    if -EPS <= t <= 1.0 + EPS and -EPS <= u <= 1.0 + EPS:
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
    return None


def brute_force_intersections(segments: Sequence[Segment]) -> List[Tuple[float, float, int, int]]:
    segs = [s.normalized() for s in segments]
    out: List[Tuple[float, float, int, int]] = []
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            pt = segment_intersection(segs[i], segs[j])
            if pt is not None:
                id1, id2 = sorted((segs[i].sid, segs[j].sid))
                out.append((pt[0], pt[1], id1, id2))
    out.sort(key=lambda r: (round(r[0], 6), round(r[1], 6), r[2], r[3]))
    return out


def bentley_ottmann(segments: Sequence[Segment]) -> Tuple[List[Tuple[float, float, int, int]], List[Dict]]:
    """Degeneracy-safe sweep-line algorithm grouping co-located events at (x, y) and handling verticals."""
    segs = {s.sid: s.normalized() for s in segments}
    # Priority queue of event x-coordinates; we group all events at the same x (within EPS)
    pq: List[Tuple[float, int, int, int]] = []  # (x, etype, s1, s2): 0=start, 1=intersection, 2=end
    for s in segs.values():
        heapq.heappush(pq, (s.x1, 0, s.sid, -1))
        if not s.is_vertical:
            heapq.heappush(pq, (s.x2, 2, s.sid, -1))

    status: List[int] = []  # non-vertical active segments ordered by y(x)
    reported: Dict[Tuple[int, int], Tuple[float, float]] = {}
    scheduled: Set[Tuple[int, int]] = set()
    trace: List[Dict] = []

    def sort_status(x_eval: float) -> None:
        status.sort(key=lambda sid: (
            round(segs[sid].y_at(x_eval), 7),
            (segs[sid].y2 - segs[sid].y1) / (segs[sid].x2 - segs[sid].x1),
            sid,
        ))

    def test_pair(id_a: int, id_b: int, cur_x: float) -> None:
        id1, id2 = (id_a, id_b) if id_a < id_b else (id_b, id_a)
        if (id1, id2) in reported or (id1, id2) in scheduled:
            return
        pt = segment_intersection(segs[id1], segs[id2])
        if pt is not None and pt[0] >= cur_x - EPS:
            scheduled.add((id1, id2))
            heapq.heappush(pq, (pt[0], 1, id1, id2))

    while pq:
        cur_x = pq[0][0]
        batch = []
        while pq and abs(pq[0][0] - cur_x) <= 1e-7:
            batch.append(heapq.heappop(pq))

        starts = [s1 for _, et, s1, _ in batch if et == 0]
        ends = [s1 for _, et, s1, _ in batch if et == 2]
        ixs = [(s1, s2) for _, et, s1, s2 in batch if et == 1]

        vertical_starts = [sid for sid in starts if segs[sid].is_vertical]
        normal_starts = [sid for sid in starts if not segs[sid].is_vertical]

        # Insert non-vertical starts
        for sid in normal_starts:
            if sid not in status:
                status.append(sid)

        # Record scheduled intersections at cur_x
        for s1, s2 in ixs:
            pt = segment_intersection(segs[s1], segs[s2])
            if pt is not None:
                reported[(s1, s2)] = pt

        # Cluster all active segments that share the same y at cur_x (handles 3-way, 4-way, T-junctions & collinear!)
        sort_status(cur_x)
        i = 0
        while i < len(status):
            y_ref = segs[status[i]].y_at(cur_x)
            j = i + 1
            while j < len(status) and abs(segs[status[j]].y_at(cur_x) - y_ref) <= 1e-6:
                j += 1
            if j - i >= 2:
                cluster = status[i:j]
                for a_idx in range(len(cluster)):
                    for b_idx in range(a_idx + 1, len(cluster)):
                        id1, id2 = sorted((cluster[a_idx], cluster[b_idx]))
                        if (id1, id2) not in reported:
                            pt = segment_intersection(segs[id1], segs[id2])
                            if pt is not None:
                                reported[(id1, id2)] = pt
            i = j

        # Check vertical segments arriving at cur_x against active status + other verticals at cur_x
        for vsid in vertical_starts:
            vs = segs[vsid]
            for other in status:
                pt = segment_intersection(vs, segs[other])
                if pt is not None:
                    id1, id2 = sorted((vsid, other))
                    reported[(id1, id2)] = pt
        for a_idx in range(len(vertical_starts)):
            for b_idx in range(a_idx + 1, len(vertical_starts)):
                id1, id2 = sorted((vertical_starts[a_idx], vertical_starts[b_idx]))
                pt = segment_intersection(segs[id1], segs[id2])
                if pt is not None:
                    reported[(id1, id2)] = pt

        # Remove ending segments
        for sid in ends:
            if sid in status:
                status.remove(sid)

        # Re-sort status just past cur_x and check adjacent pairs
        sort_status(cur_x + 1e-6)
        for k in range(len(status) - 1):
            test_pair(status[k], status[k + 1], cur_x)

        trace.append({"x": cur_x, "starts": starts, "ends": ends, "status": list(status), "reported_count": len(reported)})

    out = [(pt[0], pt[1], k[0], k[1]) for k, pt in reported.items()]
    out.sort(key=lambda r: (round(r[0], 6), round(r[1], 6), r[2], r[3]))
    return out, trace
