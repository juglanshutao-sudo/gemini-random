"""Tak 5x5 Stacking Strategy Game Engine with Union-Find Road-Win Detection."""
from collections import deque
from typing import List, Optional, Tuple


class TakBoard:
    def __init__(self, size: int = 5):
        if isinstance(size, bool) or not isinstance(size, int) or size < 3 or size > 6:
            raise ValueError("size must be an integer in 3..6")
        self.size = size
        # Each cell is a list of (owner: 0|1, kind: 'F'|'S'|'C') bottom->top
        self.grid: List[List[List[Tuple[int, str]]]] = [[[] for _ in range(size)] for _ in range(size)]
        self.turn = 0
        self.capstones = [1, 1]

    def place(self, r: int, c: int, kind: str = "F"):
        if kind not in ("F", "S", "C"):
            raise ValueError("kind must be F, S, or C")
        if not (0 <= r < self.size and 0 <= c < self.size):
            raise ValueError("out of bounds")
        if self.grid[r][c]:
            raise ValueError("cell already occupied")
        if kind == "C":
            if self.capstones[self.turn] <= 0:
                raise ValueError("no capstone remaining")
            self.capstones[self.turn] -= 1
        self.grid[r][c].append((self.turn, kind))
        self.turn = 1 - self.turn

    def move_stack(self, r: int, c: int, dr: int, dc: int, drops: Tuple[int, ...]):
        if (dr, dc) not in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            raise ValueError("must move orthogonally")
        if not drops or any(isinstance(d, bool) or not isinstance(d, int) or d <= 0 for d in drops):
            raise ValueError("drops must be positive integers")
        total = sum(drops)
        if total > self.size:
            raise ValueError("carry limit exceeded")
        src = self.grid[r][c]
        if len(src) < total or src[-1][0] != self.turn:
            raise ValueError("invalid stack ownership or count")
        carried = src[-total:]
        # Validate path before mutating
        nr, nc = r, c
        idx = 0
        for step_i, cnt in enumerate(drops):
            nr += dr
            nc += dc
            if not (0 <= nr < self.size and 0 <= nc < self.size):
                raise ValueError("move leaves board")
            dest = self.grid[nr][nc]
            if dest:
                top_kind = dest[-1][1]
                if top_kind == "C":
                    raise ValueError("cannot stack onto a capstone")
                if top_kind == "S":
                    # Only a lone capstone on final step can flatten a standing wall
                    if not (step_i == len(drops) - 1 and cnt == 1 and carried[idx][1] == "C"):
                        raise ValueError("cannot stack onto standing wall without lone capstone")
            idx += cnt
        # Commit
        del src[-total:]
        nr, nc = r, c
        idx = 0
        for cnt in drops:
            nr += dr
            nc += dc
            dest = self.grid[nr][nc]
            if dest and dest[-1][1] == "S":
                dest[-1] = (dest[-1][0], "F")  # flattened by capstone
            dest.extend(carried[idx : idx + cnt])
            idx += cnt
        self.turn = 1 - self.turn

    def has_road(self, player: int) -> bool:
        n = self.size

        def is_road_cell(r: int, c: int) -> bool:
            st = self.grid[r][c]
            return bool(st) and st[-1][0] == player and st[-1][1] in ("F", "C")

        # Top-to-Bottom or Left-to-Right BFS
        for starts, is_goal in (
            ([(0, c) for c in range(n) if is_road_cell(0, c)], lambda r, c: r == n - 1),
            ([(r, 0) for r in range(n) if is_road_cell(r, 0)], lambda r, c: c == n - 1),
        ):
            vis = set(starts)
            q = deque(starts)
            while q:
                r, c = q.popleft()
                if is_goal(r, c):
                    return True
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < n and 0 <= nc < n and (nr, nc) not in vis and is_road_cell(nr, nc):
                        vis.add((nr, nc))
                        q.append((nr, nc))
        return False
