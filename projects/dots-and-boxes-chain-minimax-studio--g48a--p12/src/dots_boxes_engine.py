"""Dots and Boxes engine (V2): strict edge bounds validation, depth>=1 guard."""
from __future__ import annotations
from typing import List, Optional, Tuple

Edge = Tuple[str, int, int]


class DotsAndBoxes:
    def __init__(self, rows: int = 3, cols: int = 3):
        if any(isinstance(x, bool) or not isinstance(x, int) or x < 1 for x in (rows, cols)):
            raise ValueError("rows and cols must be ints >= 1")
        self.rows = rows
        self.cols = cols
        self.h = [[False] * cols for _ in range(rows + 1)]
        self.v = [[False] * (cols + 1) for _ in range(rows)]
        self.owner = [[0] * cols for _ in range(rows)]
        self.scores = {1: 0, -1: 0}
        self.turn = 1

    def clone(self) -> "DotsAndBoxes":
        g = DotsAndBoxes.__new__(DotsAndBoxes)
        g.rows, g.cols = self.rows, self.cols
        g.h = [row[:] for row in self.h]
        g.v = [row[:] for row in self.v]
        g.owner = [row[:] for row in self.owner]
        g.scores = dict(self.scores)
        g.turn = self.turn
        return g

    def legal_moves(self) -> List[Edge]:
        mvs: List[Edge] = []
        for r in range(self.rows + 1):
            for c in range(self.cols):
                if not self.h[r][c]:
                    mvs.append(("h", r, c))
        for r in range(self.rows):
            for c in range(self.cols + 1):
                if not self.v[r][c]:
                    mvs.append(("v", r, c))
        return mvs

    def _box_sides(self, r: int, c: int) -> int:
        return int(self.h[r][c]) + int(self.h[r + 1][c]) + int(self.v[r][c]) + int(self.v[r][c + 1])

    def apply(self, edge: Edge) -> int:
        kind, r, c = edge
        if any(isinstance(x, bool) or not isinstance(x, int) for x in (r, c)):
            raise ValueError("Edge indices must be ints")
        if kind == "h":
            if not (0 <= r <= self.rows and 0 <= c < self.cols):
                raise ValueError("Horizontal edge out of bounds")
            if self.h[r][c]:
                raise ValueError("Edge already claimed")
            self.h[r][c] = True
        elif kind == "v":
            if not (0 <= r < self.rows and 0 <= c <= self.cols):
                raise ValueError("Vertical edge out of bounds")
            if self.v[r][c]:
                raise ValueError("Edge already claimed")
            self.v[r][c] = True
        else:
            raise ValueError("Invalid edge kind")

        gained = 0
        for br in range(self.rows):
            for bc in range(self.cols):
                if self.owner[br][bc] == 0 and self._box_sides(br, bc) == 4:
                    self.owner[br][bc] = self.turn
                    self.scores[self.turn] += 1
                    gained += 1
        if gained == 0:
            self.turn = -self.turn
        return gained

    def is_over(self) -> bool:
        return (self.scores[1] + self.scores[-1]) == self.rows * self.cols

    def evaluate(self) -> int:
        diff = self.scores[1] - self.scores[-1]
        if self.is_over():
            return diff * 100
        three_sided = sum(1 for r in range(self.rows) for c in range(self.cols)
                          if self.owner[r][c] == 0 and self._box_sides(r, c) == 3)
        return diff * 10 + (3 * three_sided if self.turn == 1 else -3 * three_sided)

    def best_move(self, depth: int = 3) -> Optional[Edge]:
        if isinstance(depth, bool) or not isinstance(depth, int) or depth < 1:
            raise ValueError("depth must be int >= 1")
        mvs = self.legal_moves()
        if not mvs:
            return None
        maximizing = self.turn == 1
        best_mv = mvs[0]
        best_val = -10**9 if maximizing else 10**9

        def ab(node: "DotsAndBoxes", d: int, alpha: int, beta: int) -> int:
            if d <= 0 or node.is_over():
                return node.evaluate()
            if node.turn == 1:
                v = -10**9
                for m in node.legal_moves():
                    ch = node.clone(); ch.apply(m)
                    v = max(v, ab(ch, d - 1, alpha, beta))
                    alpha = max(alpha, v)
                    if alpha >= beta:
                        break
                return v
            else:
                v = 10**9
                for m in node.legal_moves():
                    ch = node.clone(); ch.apply(m)
                    v = min(v, ab(ch, d - 1, alpha, beta))
                    beta = min(beta, v)
                    if alpha >= beta:
                        break
                return v

        for mv in mvs:
            ch = self.clone(); ch.apply(mv)
            val = ab(ch, depth - 1, -10**9, 10**9)
            if (maximizing and val > best_val) or ((not maximizing) and val < best_val):
                best_val = val
                best_mv = mv
        return best_mv
