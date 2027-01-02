"""2D 4-Connected Component Labeling (CCL) Algorithms in Pure Python.

Compares four exact algorithms returning canonically relabeled masks (raster-order IDs 1..K):
1. bfs_flood_ccl: Queue-based BFS flood fill
2. dfs_flood_ccl: Iterative stack-based DFS flood fill
3. two_pass_uf_ccl: Classic Hoshen-Kopelman Two-Pass Union-Find
4. run_length_scanline_ccl: Horizontal run-length encoding + interval overlap Union-Find
"""
from collections import deque
from typing import List, Tuple


def _validate(grid: List[List[int]]) -> Tuple[int, int]:
    if not grid or not grid[0]:
        raise ValueError("grid must be non-empty")
    w = len(grid[0])
    for row in grid:
        if len(row) != w:
            raise ValueError("grid rows must have equal length")
        for v in row:
            if isinstance(v, bool) or not isinstance(v, int) or v not in (0, 1):
                raise ValueError("grid entries must be integer 0 or 1")
    return len(grid), w


def canonicalize(labels: List[List[int]]) -> Tuple[List[List[int]], int]:
    if not labels or not labels[0]:
        raise ValueError('labels must be non-empty')
    h, w = len(labels), len(labels[0])
    remap = {}
    nxt = 1
    out = [[0] * w for _ in range(h)]
    for y in range(h):
        src = labels[y]
        dst = out[y]
        for x in range(w):
            v = src[x]
            if v:
                c = remap.get(v)
                if c is None:
                    c = nxt
                    remap[v] = c
                    nxt += 1
                dst[x] = c
    return out, nxt - 1


def bfs_flood_ccl(grid: List[List[int]]) -> Tuple[List[List[int]], int]:
    h, w = _validate(grid)
    labels = [[0] * w for _ in range(h)]
    cid = 0
    for y in range(h):
        for x in range(w):
            if grid[y][x] == 1 and labels[y][x] == 0:
                cid += 1
                labels[y][x] = cid
                q = deque([(y, x)])
                while q:
                    cy, cx = q.popleft()
                    if cy > 0 and grid[cy - 1][cx] == 1 and labels[cy - 1][cx] == 0:
                        labels[cy - 1][cx] = cid
                        q.append((cy - 1, cx))
                    if cy + 1 < h and grid[cy + 1][cx] == 1 and labels[cy + 1][cx] == 0:
                        labels[cy + 1][cx] = cid
                        q.append((cy + 1, cx))
                    if cx > 0 and grid[cy][cx - 1] == 1 and labels[cy][cx - 1] == 0:
                        labels[cy][cx - 1] = cid
                        q.append((cy, cx - 1))
                    if cx + 1 < w and grid[cy][cx + 1] == 1 and labels[cy][cx + 1] == 0:
                        labels[cy][cx + 1] = cid
                        q.append((cy, cx + 1))
    return labels, cid


def dfs_flood_ccl(grid: List[List[int]]) -> Tuple[List[List[int]], int]:
    h, w = _validate(grid)
    labels = [[0] * w for _ in range(h)]
    cid = 0
    for y in range(h):
        for x in range(w):
            if grid[y][x] == 1 and labels[y][x] == 0:
                cid += 1
                labels[y][x] = cid
                st = [(y, x)]
                while st:
                    cy, cx = st.pop()
                    if cy > 0 and grid[cy - 1][cx] == 1 and labels[cy - 1][cx] == 0:
                        labels[cy - 1][cx] = cid
                        st.append((cy - 1, cx))
                    if cy + 1 < h and grid[cy + 1][cx] == 1 and labels[cy + 1][cx] == 0:
                        labels[cy + 1][cx] = cid
                        st.append((cy + 1, cx))
                    if cx > 0 and grid[cy][cx - 1] == 1 and labels[cy][cx - 1] == 0:
                        labels[cy][cx - 1] = cid
                        st.append((cy, cx - 1))
                    if cx + 1 < w and grid[cy][cx + 1] == 1 and labels[cy][cx + 1] == 0:
                        labels[cy][cx + 1] = cid
                        st.append((cy, cx + 1))
    return labels, cid


def two_pass_uf_ccl(grid: List[List[int]]) -> Tuple[List[List[int]], int]:
    h, w = _validate(grid)
    labels = [[0] * w for _ in range(h)]
    parent = [0]

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a: int, b: int) -> int:
        ra, rb = find(a), find(b)
        if ra == rb:
            return ra
        if ra < rb:
            parent[rb] = ra
            return ra
        parent[ra] = rb
        return rb

    for y in range(h):
        row = grid[y]
        lrow = labels[y]
        prow = labels[y - 1] if y > 0 else None
        for x in range(w):
            if row[x] == 0:
                continue
            up = prow[x] if prow is not None else 0
            left = lrow[x - 1] if x > 0 else 0
            if up and left:
                lrow[x] = union(up, left)
            elif up:
                lrow[x] = up
            elif left:
                lrow[x] = left
            else:
                nid = len(parent)
                parent.append(nid)
                lrow[x] = nid

    # Second pass: canonicalize in raster order
    remap = {}
    nxt = 1
    for y in range(h):
        lrow = labels[y]
        for x in range(w):
            v = lrow[x]
            if v:
                r = find(v)
                c = remap.get(r)
                if c is None:
                    c = nxt
                    remap[r] = c
                    nxt += 1
                lrow[x] = c
    return labels, nxt - 1


def run_length_scanline_ccl(grid: List[List[int]]) -> Tuple[List[List[int]], int]:
    """Extract horizontal 1-runs per row, union overlapping runs with previous row."""
    h, w = _validate(grid)
    parent = [0]

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a: int, b: int):
        ra, rb = find(a), find(b)
        if ra != rb:
            if ra < rb:
                parent[rb] = ra
            else:
                parent[ra] = rb

    all_runs = []
    prev_runs = []  # list of (x0, x1_excl, label)
    for y in range(h):
        row = grid[y]
        cur_runs = []
        x = 0
        while x < w:
            if row[x] == 1:
                x0 = x
                while x < w and row[x] == 1:
                    x += 1
                nid = len(parent)
                parent.append(nid)
                cur_runs.append([x0, x, nid])
            else:
                x += 1
        # Two-pointer interval overlap between prev_runs and cur_runs
        i = j = 0
        np, nc = len(prev_runs), len(cur_runs)
        while i < np and j < nc:
            p0, p1, pl = prev_runs[i]
            c0, c1, cl = cur_runs[j]
            if p1 <= c0:
                i += 1
            elif c1 <= p0:
                j += 1
            else:
                union(pl, cl)
                if p1 < c1:
                    i += 1
                else:
                    j += 1
        all_runs.append(cur_runs)
        prev_runs = cur_runs

    labels = [[0] * w for _ in range(h)]
    remap = {}
    nxt = 1
    for y, runs in enumerate(all_runs):
        lrow = labels[y]
        for x0, x1, raw_lbl in runs:
            r = find(raw_lbl)
            c = remap.get(r)
            if c is None:
                c = nxt
                remap[r] = c
                nxt += 1
            for x in range(x0, x1):
                lrow[x] = c
    return labels, nxt - 1
