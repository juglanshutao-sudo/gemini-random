"""Burkhard-Keller (BK-Tree) metric fuzzy search engine (V2): true Damerau-Levenshtein metric & strict validation."""
from __future__ import annotations
from typing import Callable, Dict, Generic, List, Optional, Tuple, TypeVar

T = TypeVar("T")


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[-1]


def damerau_levenshtein(a: str, b: str) -> int:
    """True Damerau-Levenshtein distance (unrestricted transpositions, satisfies triangle inequality)."""
    la, lb = len(a), len(b)
    max_d = la + lb
    d = [[0] * (lb + 2) for _ in range(la + 2)]
    d[0][0] = max_d
    for i in range(la + 1):
        d[i + 1][0] = max_d
        d[i + 1][1] = i
    for j in range(lb + 1):
        d[0][j + 1] = max_d
        d[1][j + 1] = j
    da: Dict[str, int] = {}
    for i in range(1, la + 1):
        db = 0
        for j in range(1, lb + 1):
            i1 = da.get(b[j - 1], 0)
            j1 = db
            cost = 0 if a[i - 1] == b[j - 1] else 1
            if cost == 0:
                db = j
            d[i + 1][j + 1] = min(
                d[i][j] + cost,
                d[i + 1][j] + 1,
                d[i][j + 1] + 1,
                d[i1][j1] + (i - i1 - 1) + 1 + (j - j1 - 1),
            )
        da[a[i - 1]] = i
    return d[la + 1][lb + 1]


def _check_dist(d: int) -> int:
    if isinstance(d, bool) or not isinstance(d, int) or d < 0:
        raise ValueError(f"Metric must return non-negative int, got {d!r}")
    return d


class _Node(Generic[T]):
    __slots__ = ("item", "children")

    def __init__(self, item: T):
        self.item = item
        self.children: Dict[int, _Node[T]] = {}


class BKTree(Generic[T]):
    def __init__(self, metric: Callable[[T, T], int] = levenshtein):
        self.metric = metric
        self.root: Optional[_Node[T]] = None
        self.size = 0

    def insert(self, item: T) -> bool:
        if self.root is None:
            self.root = _Node(item)
            self.size = 1
            return True
        cur = self.root
        while True:
            d = _check_dist(self.metric(item, cur.item))
            if d == 0:
                return False
            nxt = cur.children.get(d)
            if nxt is None:
                cur.children[d] = _Node(item)
                self.size += 1
                return True
            cur = nxt

    def query(self, target: T, max_dist: int) -> Tuple[List[Tuple[int, T]], int]:
        if isinstance(max_dist, bool) or not isinstance(max_dist, int) or max_dist < 0:
            raise ValueError("max_dist must be non-negative int")
        if self.root is None:
            return [], 0
        hits: List[Tuple[int, T]] = []
        visited = 0
        stack = [self.root]
        while stack:
            node = stack.pop()
            visited += 1
            d = _check_dist(self.metric(target, node.item))
            if d <= max_dist:
                hits.append((d, node.item))
            lo, hi = d - max_dist, d + max_dist
            for edge_d, child in node.children.items():
                if lo <= edge_d <= hi:
                    stack.append(child)
        try:
            hits.sort(key=lambda x: (x[0], x[1]))
        except TypeError:
            hits.sort(key=lambda x: (x[0], repr(x[1])))
        return hits, visited
