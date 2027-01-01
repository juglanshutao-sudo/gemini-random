"""Four exact shortest-path grid search algorithms (4-neighbor unit-cost grids)."""

from collections import deque
import heapq

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _validate_grid(grid, start, goal):
    if not grid or not grid[0]:
        raise ValueError("Grid must be non-empty")
    h, w = len(grid), len(grid[0])
    sr, sc = start
    gr, gc = goal
    if not (0 <= sr < h and 0 <= sc < w and 0 <= gr < h and 0 <= gc < w):
        raise ValueError("Start or goal out of bounds")
    if grid[sr][sc] or grid[gr][gc]:
        raise ValueError("Start or goal is blocked")
    return h, w


def standard_bfs(grid, start: tuple[int, int], goal: tuple[int, int]) -> tuple[int, int]:
    """Standard BFS (equivalent to Dijkstra on unit-cost grids). Returns (dist, expanded)."""
    h, w = _validate_grid(grid, start, goal)
    if start == goal:
        return 0, 0
    dist = {start: 0}
    q = deque([start])
    expanded = 0
    while q:
        r, c = q.popleft()
        expanded += 1
        d = dist[(r, c)]
        nd = d + 1
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and not grid[nr][nc]:
                nxt = (nr, nc)
                if nxt == goal:
                    return nd, expanded
                if nxt not in dist:
                    dist[nxt] = nd
                    q.append(nxt)
    return -1, expanded


def bidir_bfs(grid, start: tuple[int, int], goal: tuple[int, int]) -> tuple[int, int]:
    """Bidirectional BFS expanding the smaller frontier each level. Returns (dist, expanded)."""
    h, w = _validate_grid(grid, start, goal)
    if start == goal:
        return 0, 0
    dist_f = {start: 0}
    dist_b = {goal: 0}
    qf = deque([start])
    qb = deque([goal])
    expanded = 0
    while qf and qb:
        if len(qf) <= len(qb):
            for _ in range(len(qf)):
                r, c = qf.popleft()
                expanded += 1
                nd = dist_f[(r, c)] + 1
                for dr, dc in DIRS:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < h and 0 <= nc < w and not grid[nr][nc]:
                        nxt = (nr, nc)
                        if nxt in dist_b:
                            return nd + dist_b[nxt], expanded
                        if nxt not in dist_f:
                            dist_f[nxt] = nd
                            qf.append(nxt)
        else:
            for _ in range(len(qb)):
                r, c = qb.popleft()
                expanded += 1
                nd = dist_b[(r, c)] + 1
                for dr, dc in DIRS:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < h and 0 <= nc < w and not grid[nr][nc]:
                        nxt = (nr, nc)
                        if nxt in dist_f:
                            return nd + dist_f[nxt], expanded
                        if nxt not in dist_b:
                            dist_b[nxt] = nd
                            qb.append(nxt)
    return -1, expanded


def astar_manhattan(grid, start: tuple[int, int], goal: tuple[int, int]) -> tuple[int, int]:
    """Exact A* with admissible & consistent Manhattan heuristic. Returns (dist, expanded)."""
    h, w = _validate_grid(grid, start, goal)
    if start == goal:
        return 0, 0
    gr, gc = goal
    g_score = {start: 0}
    heap = [(abs(start[0] - gr) + abs(start[1] - gc), 0, start[0], start[1])]
    expanded = 0
    while heap:
        _, g, r, c = heapq.heappop(heap)
        if g > g_score.get((r, c), 10**18):
            continue
        if (r, c) == goal:
            return g, expanded
        expanded += 1
        ng = g + 1
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and not grid[nr][nc]:
                nxt = (nr, nc)
                if ng < g_score.get(nxt, 10**18):
                    g_score[nxt] = ng
                    heapq.heappush(heap, (ng + abs(nr - gr) + abs(nc - gc), ng, nr, nc))
    return -1, expanded


def bidir_astar_manhattan(grid, start: tuple[int, int], goal: tuple[int, int]) -> tuple[int, int]:
    """Exact Bidirectional A* with exact lower-bound termination (mu <= min_f_fwd + min_f_bwd? No: mu <= min(top_f, top_b))."""
    h, w = _validate_grid(grid, start, goal)
    if start == goal:
        return 0, 0
    sr, sc = start
    gr, gc = goal
    g_f = {start: 0}
    g_b = {goal: 0}
    closed_f = set()
    closed_b = set()
    hf = [(abs(sr - gr) + abs(sc - gc), 0, sr, sc)]
    hb = [(abs(gr - sr) + abs(gc - sc), 0, gr, gc)]
    mu = 10**18
    expanded = 0

    while hf and hb:
        # Clean stale tops
        while hf and hf[0][1] > g_f.get((hf[0][2], hf[0][3]), 10**18):
            heapq.heappop(hf)
        while hb and hb[0][1] > g_b.get((hb[0][2], hb[0][3]), 10**18):
            heapq.heappop(hb)
        if not hf or not hb:
            break
        # Admissible stopping condition: since h_f(u) <= d(u, goal) and h_b(v) <= d(start, v),
        # any path through an unexpanded forward node has length >= f_f_min, and similarly >= f_b_min.
        if mu <= max(hf[0][0], hb[0][0]):
            break
        if hf[0][0] <= hb[0][0]:
            _, g, r, c = heapq.heappop(hf)
            u = (r, c)
            if u in closed_f:
                continue
            closed_f.add(u)
            expanded += 1
            if u in g_b and g + g_b[u] < mu:
                mu = g + g_b[u]
            ng = g + 1
            for dr, dc in DIRS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < h and 0 <= nc < w and not grid[nr][nc]:
                    nxt = (nr, nc)
                    if ng < g_f.get(nxt, 10**18):
                        g_f[nxt] = ng
                        if nxt in g_b and ng + g_b[nxt] < mu:
                            mu = ng + g_b[nxt]
                        heapq.heappush(hf, (ng + abs(nr - gr) + abs(nc - gc), ng, nr, nc))
        else:
            _, g, r, c = heapq.heappop(hb)
            u = (r, c)
            if u in closed_b:
                continue
            closed_b.add(u)
            expanded += 1
            if u in g_f and g + g_f[u] < mu:
                mu = g + g_f[u]
            ng = g + 1
            for dr, dc in DIRS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < h and 0 <= nc < w and not grid[nr][nc]:
                    nxt = (nr, nc)
                    if ng < g_b.get(nxt, 10**18):
                        g_b[nxt] = ng
                        if nxt in g_f and ng + g_f[nxt] < mu:
                            mu = ng + g_f[nxt]
                        heapq.heappush(hb, (ng + abs(nr - sr) + abs(nc - sc), ng, nr, nc))
    return (-1 if mu == 10**18 else mu), expanded
