"""7x7 Hex Connection Board Game Engine (V2: post-win guards & strict int validation)."""
from __future__ import annotations
import random
from typing import List, Optional, Tuple

DIRS = [(-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0)]


class HexGame:
    def __init__(self, size: int = 7):
        if not isinstance(size, int) or isinstance(size, bool) or size < 3 or size > 11:
            raise ValueError("Board size must be between 3 and 11")
        self.size = size
        self.board = [[0] * size for _ in range(size)]
        self.turn = 1
        self.moves = 0

    def legal_moves(self) -> List[Tuple[int, int]]:
        if self.winner() is not None:
            return []
        return [(r, c) for r in range(self.size) for c in range(self.size) if self.board[r][c] == 0]

    def play(self, r: int, c: int) -> None:
        if self.winner() is not None:
            raise ValueError("Game already finished")
        if not (isinstance(r, int) and isinstance(c, int)) or isinstance(r, bool) or isinstance(c, bool):
            raise ValueError("Coordinates must be integers")
        if not (0 <= r < self.size and 0 <= c < self.size):
            raise ValueError("Coordinates out of bounds")
        if self.board[r][c] != 0:
            raise ValueError("Cell already occupied")
        self.board[r][c] = self.turn
        self.moves += 1
        self.turn = 2 if self.turn == 1 else 1

    def winner(self) -> Optional[int]:
        n = self.size
        for player in (1, 2):
            parent = list(range(n * n + 2))
            src, dst = n * n, n * n + 1

            def find(x: int) -> int:
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x

            def union(a: int, b: int) -> None:
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[rb] = ra

            for r in range(n):
                for c in range(n):
                    if self.board[r][c] != player:
                        continue
                    idx = r * n + c
                    if player == 1:
                        if r == 0: union(idx, src)
                        if r == n - 1: union(idx, dst)
                    else:
                        if c == 0: union(idx, src)
                        if c == n - 1: union(idx, dst)
                    for dr, dc in DIRS:
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < n and 0 <= nc < n and self.board[nr][nc] == player:
                            union(idx, nr * n + nc)
            if find(src) == find(dst):
                return player
        return None

    def best_move(self, playouts: int = 40, seed: int = 49) -> Tuple[int, int]:
        if self.winner() is not None:
            raise ValueError("Game already finished")
        if not isinstance(playouts, int) or isinstance(playouts, bool) or playouts < 1:
            raise ValueError("playouts must be >= 1")
        moves = self.legal_moves()
        if not moves:
            raise ValueError("No legal moves")
        rng = random.Random(seed)
        me = self.turn
        best_m = moves[0]
        best_score = -1
        for mr, mc in moves:
            wins = 0
            for _ in range(playouts):
                sim = [row[:] for row in self.board]
                sim[mr][mc] = me
                rem = [(r, c) for r, c in moves if (r, c) != (mr, mc)]
                rng.shuffle(rem)
                cur = 2 if me == 1 else 1
                for r, c in rem:
                    sim[r][c] = cur
                    cur = 2 if cur == 1 else 1
                n = self.size
                parent = list(range(n * n + 2))
                src, dst = n * n, n * n + 1
                for r in range(n):
                    for c in range(n):
                        if sim[r][c] != me:
                            continue
                        idx = r * n + c
                        if (me == 1 and r == 0) or (me == 2 and c == 0):
                            ra, rb = idx, src
                            while parent[ra] != ra: ra = parent[ra]
                            while parent[rb] != rb: rb = parent[rb]
                            parent[rb] = ra
                        if (me == 1 and r == n - 1) or (me == 2 and c == n - 1):
                            ra, rb = idx, dst
                            while parent[ra] != ra: ra = parent[ra]
                            while parent[rb] != rb: rb = parent[rb]
                            parent[rb] = ra
                        for dr, dc in ((0, 1), (1, 0), (1, -1)):
                            nr, nc = r + dr, c + dc
                            if 0 <= nr < n and 0 <= nc < n and sim[nr][nc] == me:
                                ra, rb = idx, nr * n + nc
                                while parent[ra] != ra: ra = parent[ra]
                                while parent[rb] != rb: rb = parent[rb]
                                parent[rb] = ra
                ra, rb = src, dst
                while parent[ra] != ra: ra = parent[ra]
                while parent[rb] != rb: rb = parent[rb]
                if ra == rb:
                    wins += 1
            if wins > best_score:
                best_score = wins
                best_m = (mr, mc)
        return best_m
