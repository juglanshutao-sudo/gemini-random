"""Breakthrough (8x8) chess-pawn game engine with Alpha-Beta Minimax AI."""
from __future__ import annotations
from typing import List, Optional, Tuple

Move = Tuple[int, int, int, int]  # (r1, c1, r2, c2)


class BreakthroughBoard:
    def __init__(self, size: int = 8):
        if isinstance(size, bool) or not isinstance(size, int) or size < 4:
            raise ValueError("size must be int >= 4")
        self.size = size
        self.grid = [[0] * size for _ in range(size)]
        for r in range(2):
            for c in range(size):
                self.grid[r][c] = -1  # Black (AI, moves down +1)
                self.grid[size - 1 - r][c] = 1  # White (Human, moves up -1)
        self.turn = 1
        self.winner = 0

    def clone(self) -> "BreakthroughBoard":
        b = BreakthroughBoard.__new__(BreakthroughBoard)
        b.size = self.size
        b.grid = [row[:] for row in self.grid]
        b.turn = self.turn
        b.winner = self.winner
        return b

    def legal_moves(self) -> List[Move]:
        if self.winner != 0:
            return []
        moves: List[Move] = []
        dr = -1 if self.turn == 1 else 1
        n = self.size
        for r in range(n):
            nr = r + dr
            if not (0 <= nr < n):
                continue
            for c in range(n):
                if self.grid[r][c] != self.turn:
                    continue
                if self.grid[nr][c] == 0:
                    moves.append((r, c, nr, c))
                for dc in (-1, 1):
                    nc = c + dc
                    if 0 <= nc < n and self.grid[nr][nc] != self.turn:
                        moves.append((r, c, nr, nc))
        return moves

    def apply(self, mv: Move) -> None:
        if self.winner != 0:
            raise ValueError("Game is already over")
        r1, c1, r2, c2 = mv
        if mv not in self.legal_moves():
            raise ValueError(f"Illegal move: {mv}")
        self.grid[r2][c2] = self.turn
        self.grid[r1][c1] = 0
        if (self.turn == 1 and r2 == 0) or (self.turn == -1 and r2 == self.size - 1):
            self.winner = self.turn
        else:
            opp = -self.turn
            if not any(self.grid[r][c] == opp for r in range(self.size) for c in range(self.size)):
                self.winner = self.turn
        self.turn = -self.turn

    def evaluate(self) -> int:
        if self.winner != 0:
            return 10000 * self.winner
        score = 0
        n = self.size
        for r in range(n):
            for c in range(n):
                p = self.grid[r][c]
                if p == 1:
                    adv = n - 1 - r
                    score += 10 + adv * adv
                elif p == -1:
                    adv = r
                    score -= 10 + adv * adv
        return score

    def best_move(self, depth: int = 3) -> Optional[Move]:
        moves = self.legal_moves()
        if not moves:
            return None
        maximizing = self.turn == 1
        best_mv = moves[0]
        best_val = -10**9 if maximizing else 10**9

        def alphabeta(node: "BreakthroughBoard", d: int, alpha: int, beta: int) -> int:
            if d == 0 or node.winner != 0:
                return node.evaluate()
            mvs = node.legal_moves()
            if not mvs:
                return node.evaluate()
            if node.turn == 1:
                v = -10**9
                for m in mvs:
                    ch = node.clone()
                    ch.apply(m)
                    v = max(v, alphabeta(ch, d - 1, alpha, beta))
                    alpha = max(alpha, v)
                    if alpha >= beta:
                        break
                return v
            else:
                v = 10**9
                for m in mvs:
                    ch = node.clone()
                    ch.apply(m)
                    v = min(v, alphabeta(ch, d - 1, alpha, beta))
                    beta = min(beta, v)
                    if alpha >= beta:
                        break
                return v

        for mv in moves:
            ch = self.clone()
            ch.apply(mv)
            val = alphabeta(ch, depth - 1, -10**9, 10**9)
            if (maximizing and val > best_val) or ((not maximizing) and val < best_val):
                best_val = val
                best_mv = mv
        return best_mv
