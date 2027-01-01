"""2D Euclidean Distance Transform (EDT) V2: Felzenszwalb Exact O(N), Inlined Danielsson 4SED, Inlined Chamfer 3-4, Brute-Force."""

from __future__ import annotations
import math
from typing import Sequence

INF = 1e20


def _validate_mask(mask: Sequence[Sequence[int]]) -> tuple[int, int]:
    if isinstance(mask, (str, bytes)) or not mask:
        raise ValueError("Mask must be a non-empty 2D sequence of 0/1 ints.")
    if isinstance(mask[0], (str, bytes)) or not mask[0]:
        raise ValueError("Mask rows must be non-empty sequences (not str/bytes).")
    h = len(mask)
    w = len(mask[0])
    for row in mask:
        if isinstance(row, (str, bytes)) or len(row) != w:
            raise ValueError("Mask rows must have equal length.")
        for v in row:
            if isinstance(v, bool) or v not in (0, 1):
                raise ValueError("Mask entries must be 0 or 1 integers.")
    return h, w


def _edt_1d(f: list[float]) -> list[float]:
    n = len(f)
    v = [0] * n
    z = [0.0] * (n + 1)
    k = 0
    v[0] = 0
    z[0] = -INF
    z[1] = INF
    for q in range(1, n):
        fq = f[q]
        if fq >= INF * 0.5:
            continue
        while True:
            r = v[k]
            fr = f[r]
            if fr >= INF * 0.5:
                s = -INF
            else:
                s = ((fq + q * q) - (fr + r * r)) / (2.0 * (q - r))
            if s <= z[k]:
                k -= 1
                if k < 0:
                    k = 0
                    break
            else:
                break
        if f[v[k]] >= INF * 0.5:
            v[k] = q
            z[k] = -INF
            z[k + 1] = INF
        else:
            k += 1
            v[k] = q
            z[k] = s
            z[k + 1] = INF
    out = [INF] * n
    if f[v[0]] >= INF * 0.5:
        return out
    k = 0
    for q in range(n):
        while z[k + 1] < q:
            k += 1
        d = q - v[k]
        out[q] = d * d + f[v[k]]
    return out


def edt_felzenszwalb(mask: Sequence[Sequence[int]]) -> list[list[float]]:
    h, w = _validate_mask(mask)
    grid = [[0.0 if mask[r][c] else INF for c in range(w)] for r in range(h)]
    for c in range(w):
        col = [grid[r][c] for r in range(h)]
        res = _edt_1d(col)
        for r in range(h):
            grid[r][c] = res[r]
    out = []
    for r in range(h):
        res = _edt_1d(grid[r])
        out.append([math.sqrt(x) if x < INF * 0.5 else math.inf for x in res])
    return out


def edt_danielsson_4sed(mask: Sequence[Sequence[int]]) -> list[list[float]]:
    """Inlined Danielsson 4SED (eliminates per-pixel closure call overhead)."""
    h, w = _validate_mask(mask)
    BIG = h + w + 5
    dx = [[0 if mask[r][c] else BIG for c in range(w)] for r in range(h)]
    dy = [[0 if mask[r][c] else BIG for c in range(w)] for r in range(h)]
    # Pass 1: top-to-bottom
    for r in range(h):
        dxr, dyr = dx[r], dy[r]
        if r > 0:
            dxp, dyp = dx[r - 1], dy[r - 1]
            for c in range(w):
                cx, cy = dxp[c], dyp[c] + 1
                if cx * cx + cy * cy < dxr[c] * dxr[c] + dyr[c] * dyr[c]:
                    dxr[c], dyr[c] = cx, cy
        for c in range(1, w):
            cx, cy = dxr[c - 1] + 1, dyr[c - 1]
            if cx * cx + cy * cy < dxr[c] * dxr[c] + dyr[c] * dyr[c]:
                dxr[c], dyr[c] = cx, cy
        for c in range(w - 2, -1, -1):
            cx, cy = dxr[c + 1] + 1, dyr[c + 1]
            if cx * cx + cy * cy < dxr[c] * dxr[c] + dyr[c] * dyr[c]:
                dxr[c], dyr[c] = cx, cy
    # Pass 2: bottom-to-top
    for r in range(h - 1, -1, -1):
        dxr, dyr = dx[r], dy[r]
        if r + 1 < h:
            dxn, dyn = dx[r + 1], dy[r + 1]
            for c in range(w):
                cx, cy = dxn[c], dyn[c] + 1
                if cx * cx + cy * cy < dxr[c] * dxr[c] + dyr[c] * dyr[c]:
                    dxr[c], dyr[c] = cx, cy
        for c in range(1, w):
            cx, cy = dxr[c - 1] + 1, dyr[c - 1]
            if cx * cx + cy * cy < dxr[c] * dxr[c] + dyr[c] * dyr[c]:
                dxr[c], dyr[c] = cx, cy
        for c in range(w - 2, -1, -1):
            cx, cy = dxr[c + 1] + 1, dyr[c + 1]
            if cx * cx + cy * cy < dxr[c] * dxr[c] + dyr[c] * dyr[c]:
                dxr[c], dyr[c] = cx, cy
    return [[math.inf if dx[r][c] >= BIG else math.hypot(dx[r][c], dy[r][c]) for c in range(w)] for r in range(h)]


def edt_chamfer_3_4(mask: Sequence[Sequence[int]]) -> list[list[float]]:
    """Inlined Chamfer 3-4 integer-weighted 2-pass approximate distance transform."""
    h, w = _validate_mask(mask)
    BIG = (h + w + 5) * 4
    d = [[0 if mask[r][c] else BIG for c in range(w)] for r in range(h)]
    for r in range(h):
        dr = d[r]
        dp = d[r - 1] if r > 0 else None
        for c in range(w):
            v = dr[c]
            if dp is not None:
                t = dp[c] + 3
                if t < v:
                    v = t
                if c > 0:
                    t = dp[c - 1] + 4
                    if t < v:
                        v = t
                if c + 1 < w:
                    t = dp[c + 1] + 4
                    if t < v:
                        v = t
            if c > 0:
                t = dr[c - 1] + 3
                if t < v:
                    v = t
            dr[c] = v
    for r in range(h - 1, -1, -1):
        dr = d[r]
        dn = d[r + 1] if r + 1 < h else None
        for c in range(w - 1, -1, -1):
            v = dr[c]
            if dn is not None:
                t = dn[c] + 3
                if t < v:
                    v = t
                if c > 0:
                    t = dn[c - 1] + 4
                    if t < v:
                        v = t
                if c + 1 < w:
                    t = dn[c + 1] + 4
                    if t < v:
                        v = t
            if c + 1 < w:
                t = dr[c + 1] + 3
                if t < v:
                    v = t
            dr[c] = v
    return [[(v / 3.0) if v < BIG else math.inf for v in row] for row in d]


def edt_brute_force(mask: Sequence[Sequence[int]]) -> list[list[float]]:
    h, w = _validate_mask(mask)
    seeds = [(r, c) for r in range(h) for c in range(w) if mask[r][c]]
    if not seeds:
        return [[math.inf] * w for _ in range(h)]
    out = []
    for r in range(h):
        row = []
        for c in range(w):
            best = INF
            for sr, sc in seeds:
                d2 = (r - sr) * (r - sr) + (c - sc) * (c - sc)
                if d2 < best:
                    best = d2
            row.append(math.sqrt(best))
        out.append(row)
    return out
