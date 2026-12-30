"""Bentley-Ottmann sweep-line segment intersection algorithm with step trace & brute-force oracle."""
from __future__ import annotations
import heapq
import math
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

    def y_at(self, x: float) -> float:
        if abs(self.x2 - self.x1) < EPS:
            return min(self.y1, self.y2)
        t = (x - self.x1) / (self.x2 - self.x1)
        return self.y1 + t * (self.y2 - self.y1)


def segment_intersection(a: Segment, b: Segment) -> Optional[Tuple[float, float]]:
    """Compute exact intersection point of two non-collinear segments, or None."""
    x1, y1, x2, y2 = a.x1, a.y1, a.x2, a.y2
    x3, y3, x4, y4 = b.x1, b.y1, b.x2, b.y2
    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < EPS:
        return None
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
    u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / denom
    if -EPS <= t <= 1.0 + EPS and -EPS <= u <= 1.0 + EPS:
        px = x1 + t * (x2 - x1)
        py = y1 + t * (y2 - y1)
        return (px, py)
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
    """Sweep-line segment intersection algorithm returning (intersections, event_trace)."""
    segs = {s.sid: s.normalized() for s in segments}
    # Event tuple: (x, etype, y, sid1, sid2) where etype: 0=start, 1=intersection, 2=end
    pq: List[Tuple[float, int, float, int, int]] = []
    for s in segs.values():
        heapq.heappush(pq, (s.x1, 0, s.y1, s.sid, -1))
        heapq.heappush(pq, (s.x2, 2, s.y2, s.sid, -1))

    status: List[int] = []  # segment ids ordered by y at current sweep x
    seen_pairs: Set[Tuple[int, int]] = set()
    intersections: List[Tuple[float, float, int, int]] = []
    trace: List[Dict] = []

    def sort_status(x_eval: float) -> None:
        status.sort(key=lambda sid: (segs[sid].y_at(x_eval), (segs[sid].y2 - segs[sid].y1) / max(abs(segs[sid].x2 - segs[sid].x1), EPS), sid))

    def check_neighbors(idx_a: int, idx_b: int, cur_x: float) -> None:
        if 0 <= idx_a < len(status) and 0 <= idx_b < len(status):
            id1, id2 = sorted((status[idx_a], status[idx_b]))
            if (id1, id2) in seen_pairs:
                return
            pt = segment_intersection(segs[id1], segs[id2])
            if pt is not None and pt[0] >= cur_x - EPS:
                seen_pairs.add((id1, id2))
                heapq.heappush(pq, (pt[0], 1, pt[1], id1, id2))

    while pq:
        x, etype, y, s1, s2 = heapq.heappop(pq)
        if etype == 0:
            sort_status(x + 1e-7)
            if s1 not in status:
                status.append(s1)
                sort_status(x + 1e-7)
                idx = status.index(s1)
                check_neighbors(idx - 1, idx, x)
                check_neighbors(idx, idx + 1, x)
            trace.append({"x": x, "type": "start", "sids": [s1], "status": list(status)})
        elif etype == 2:
            if s1 in status:
                idx = status.index(s1)
                status.pop(idx)
                check_neighbors(idx - 1, idx, x)
            trace.append({"x": x, "type": "end", "sids": [s1], "status": list(status)})
        else:
            intersections.append((x, y, s1, s2))
            sort_status(x + 1e-6)
            if s1 in status and s2 in status:
                i1, i2 = status.index(s1), status.index(s2)
                lo, hi = min(i1, i2), max(i1, i2)
                check_neighbors(lo - 1, lo, x)
                check_neighbors(hi, hi + 1, x)
            trace.append({"x": x, "type": "intersection", "sids": [s1, s2], "point": [x, y], "status": list(status)})

    intersections.sort(key=lambda r: (round(r[0], 6), round(r[1], 6), r[2], r[3]))
    return intersections, trace
