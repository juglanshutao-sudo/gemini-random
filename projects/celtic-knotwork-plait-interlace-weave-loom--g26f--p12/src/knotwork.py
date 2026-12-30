"""Mathematical Celtic knotwork generator via Mercat / Kaplan-Cohen break-wall medial graph."""
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Set, Tuple

State = Tuple[int, int, int, int]


@dataclass
class CelticGrid:
    cols: int
    rows: int
    h_walls: Set[Tuple[int, int]]  # horizontal interior break-walls at (col, row), 0 <= col < cols, 1 <= row < rows
    v_walls: Set[Tuple[int, int]]  # vertical interior break-walls at (col, row), 1 <= col < cols, 0 <= row < rows


def trace_knot_strands(grid: CelticGrid) -> List[List[Tuple[float, float, bool]]]:
    """Trace all closed interwoven strands on the Mercat medial graph.
    Vertices are grid edge midpoints on a 2*cols x 2*rows integer lattice:
      - Horizontal edge midpoints: (2*c + 1, 2*r)  [odd, even]
      - Vertical edge midpoints:   (2*c, 2*r + 1)  [even, odd]
    Each diagonal step (+/-1, +/-1) moves between a horizontal and vertical edge midpoint,
    bouncing off outer boundaries and interior break-walls.
    Without interior break-walls, the number of closed strands equals gcd(cols, rows).
    """
    W = 2 * grid.cols
    H = 2 * grid.rows

    def bounce(x: int, y: int, dx: int, dy: int) -> State:
        nx, ny = x + dx, y + dy
        ndx, ndy = dx, dy
        if nx <= 0 or nx >= W:
            ndx = -ndx
        elif nx % 2 == 0 and ny % 2 == 1 and (nx // 2, ny // 2) in grid.v_walls:
            ndx = -ndx
        if ny <= 0 or ny >= H:
            ndy = -ndy
        elif ny % 2 == 0 and nx % 2 == 1 and (nx // 2, ny // 2) in grid.h_walls:
            ndy = -ndy
        return (nx, ny, ndx, ndy)

    # All medial edge midpoints (odd, even) and (even, odd)
    starts: List[State] = []
    for c in range(grid.cols):
        for r in range(grid.rows + 1):
            x, y = 2 * c + 1, 2 * r
            for dx in (-1, 1):
                for dy in (-1, 1):
                    if (y == 0 and dy < 0) or (y == H and dy > 0):
                        continue
                    starts.append((x, y, dx, dy))

    visited: Set[State] = set()
    strands: List[List[Tuple[float, float, bool]]] = []

    for start in starts:
        if start in visited:
            continue
        cur = start
        local: Set[State] = set()
        cycle: List[State] = []
        path: List[Tuple[float, float, bool]] = []
        while cur not in local:
            local.add(cur)
            cycle.append(cur)
            x, y, dx, dy = cur
            # Strictly alternating over/under parity across every diagonal step
            is_over = (len(path) % 2) == 0
            path.append((x * 0.5, y * 0.5, is_over))
            cur = bounce(x, y, dx, dy)
        for st in cycle:
            visited.add(st)
            # Mark reverse-oriented traversal of the same undirected edge segment
            # Entering st=(x,y,dx,dy) from prev=(x-dx,y-dy) corresponds to leaving (x,y) in (-dx,-dy) after bounce
            nx, ny, ndx, ndy = bounce(*st)
            visited.add((nx, ny, -st[2], -st[3]))
        if len(path) >= 4:
            strands.append(path)
    return strands


def export_svg(grid: CelticGrid, scale: float = 48.0) -> str:
    """Export two-pass over/under interlaced SVG matching the Canvas weave."""
    strands = trace_knot_strands(grid)
    w = (grid.cols + 1) * scale
    h = (grid.rows + 1) * scale
    palette = ["#d97706", "#059669", "#2563eb", "#9333ea", "#dc2626", "#0891b2"]
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}">',
        '<rect width="100%" height="100%" fill="#111827"/>',
    ]
    for is_over_pass in (False, True):
        for idx, strand in enumerate(strands):
            color = palette[idx % len(palette)]
            n = len(strand)
            for i in range(n):
                x1, y1, over = strand[i]
                if over != is_over_pass:
                    continue
                x2, y2, _ = strand[(i + 1) % n]
                ax, ay = (x1 + 0.5) * scale, (y1 + 0.5) * scale
                bx, by = (x2 + 0.5) * scale, (y2 + 0.5) * scale
                lines.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="#111827" stroke-width="14" stroke-linecap="round"/>')
                lines.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{color}" stroke-width="8" stroke-linecap="round"/>')
    lines.append("</svg>")
    return "\n".join(lines)
