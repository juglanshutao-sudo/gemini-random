"""4x5 Klotski (Huarong Dao) Sliding-Block Puzzle & Shortest-Path BFS Solver."""
from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Block:
    bid: str
    r: int
    c: int
    h: int
    w: int


class KlotskiBoard:
    ROWS = 5
    COLS = 4

    def __init__(self, blocks: List[Block]):
        if not blocks:
            raise ValueError("blocks cannot be empty")
        seen = set()
        grid = [[None] * self.COLS for _ in range(self.ROWS)]
        has_cao = False
        for b in blocks:
            if not isinstance(b.bid, str) or not b.bid.strip():
                raise ValueError('block id must be a non-empty string')
            for val in (b.r, b.c, b.h, b.w):
                if isinstance(val, bool) or not isinstance(val, int):
                    raise ValueError("coordinates and sizes must be integers")
            if b.bid in seen:
                raise ValueError(f"duplicate block id: {b.bid}")
            seen.add(b.bid)
            if b.h <= 0 or b.w <= 0 or b.r < 0 or b.c < 0 or b.r + b.h > self.ROWS or b.c + b.w > self.COLS:
                raise ValueError(f"block out of bounds: {b}")
            if b.bid == "C":
                if (b.h, b.w) != (2, 2):
                    raise ValueError("target block C must be 2x2")
                has_cao = True
            for dr in range(b.h):
                for dc in range(b.w):
                    if grid[b.r + dr][b.c + dc] is not None:
                        raise ValueError(f"overlapping blocks at ({b.r + dr}, {b.c + dc})")
                    grid[b.r + dr][b.c + dc] = b.bid
        if not has_cao:
            raise ValueError("target block 'C' (2x2) is required")
        self.blocks = tuple(sorted(blocks, key=lambda x: x.bid))

    def is_solved(self) -> bool:
        for b in self.blocks:
            if b.bid == "C":
                return b.r == 3 and b.c == 1
        return False

    def canonical_key(self) -> Tuple[Tuple[int, int, int, int], ...]:
        # Shape-equivalence canonical key (blocks of same (h,w) are interchangeable)
        return tuple(sorted((b.h, b.w, b.r, b.c) for b in self.blocks))

    def neighbors(self) -> List[Tuple[Tuple[str, int, int], "KlotskiBoard"]]:
        grid = [[None] * self.COLS for _ in range(self.ROWS)]
        for b in self.blocks:
            for dr in range(b.h):
                for dc in range(b.w):
                    grid[b.r + dr][b.c + dc] = b.bid
        out = []
        for idx, b in enumerate(self.blocks):
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = b.r + dr, b.c + dc
                if nr < 0 or nc < 0 or nr + b.h > self.ROWS or nc + b.w > self.COLS:
                    continue
                ok = True
                for rr in range(nr, nr + b.h):
                    for cc in range(nc, nc + b.w):
                        cell = grid[rr][cc]
                        if cell is not None and cell != b.bid:
                            ok = False
                            break
                    if not ok:
                        break
                if ok:
                    nb = list(self.blocks)
                    nb[idx] = Block(b.bid, nr, nc, b.h, b.w)
                    out.append(((b.bid, dr, dc), KlotskiBoard(nb)))
        return out

    def solve_bfs(self, max_states: int = 120000) -> Optional[List[Tuple[str, int, int]]]:
        if isinstance(max_states, bool) or not isinstance(max_states, int) or max_states < 1:
            raise ValueError('max_states must be >= 1')
        if self.is_solved():
            return []
        start = self.canonical_key()
        visited = {start}
        q = deque([(self, [])])
        while q and len(visited) < max_states:
            cur, path = q.popleft()
            for mv, nxt in cur.neighbors():
                if nxt.is_solved():
                    return path + [mv]
                k = nxt.canonical_key()
                if k not in visited:
                    visited.add(k)
                    q.append((nxt, path + [mv]))
        return None
