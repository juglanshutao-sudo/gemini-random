"""6x6 Reversi (Othello) Game Engine (V2: turn==0 guard & exact terminal disc scoring)."""
from __future__ import annotations
from typing import List, Optional, Tuple

DIRS = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
WEIGHTS = [
    [100, -20, 10, 10, -20, 100],
    [-20, -40, -2, -2, -40, -20],
    [10,   -2,  4,  4,  -2,  10],
    [10,   -2,  4,  4,  -2,  10],
    [-20, -40, -2, -2, -40, -20],
    [100, -20, 10, 10, -20, 100],
]


class ReversiGame:
    def __init__(self):
        self.size = 6
        self.board = [[0] * 6 for _ in range(6)]
        self.board[2][2] = self.board[3][3] = 2
        self.board[2][3] = self.board[3][2] = 1
        self.turn = 1

    def clone(self) -> "ReversiGame":
        g = ReversiGame()
        g.board = [row[:] for row in self.board]
        g.turn = self.turn
        return g

    def flips_for(self, r: int, c: int, player: int) -> List[Tuple[int, int]]:
        if player not in (1, 2) or not (0 <= r < 6 and 0 <= c < 6) or self.board[r][c] != 0:
            return []
        opp = 2 if player == 1 else 1
        flips = []
        for dr, dc in DIRS:
            line = []
            nr, nc = r + dr, c + dc
            while 0 <= nr < 6 and 0 <= nc < 6 and self.board[nr][nc] == opp:
                line.append((nr, nc))
                nr += dr
                nc += dc
            if line and 0 <= nr < 6 and 0 <= nc < 6 and self.board[nr][nc] == player:
                flips.extend(line)
        return flips

    def legal_moves(self, player: Optional[int] = None) -> List[Tuple[int, int]]:
        p = self.turn if player is None else player
        if p not in (1, 2):
            return []
        return [(r, c) for r in range(6) for c in range(6) if self.flips_for(r, c, p)]

    def play(self, r: int, c: int) -> None:
        if self.turn == 0:
            raise ValueError("Game is over")
        flips = self.flips_for(r, c, self.turn)
        if not flips:
            raise ValueError(f"Illegal move ({r}, {c}) for player {self.turn}")
        self.board[r][c] = self.turn
        for fr, fc in flips:
            self.board[fr][fc] = self.turn
        nxt = 2 if self.turn == 1 else 1
        if self.legal_moves(nxt):
            self.turn = nxt
        elif not self.legal_moves(self.turn):
            self.turn = 0

    def scores(self) -> Tuple[int, int]:
        b = sum(cell == 1 for row in self.board for cell in row)
        w = sum(cell == 2 for row in self.board for cell in row)
        return b, w

    def evaluate(self, player: int) -> int:
        if self.turn == 0:
            b, w = self.scores()
            diff = (b - w) if player == 1 else (w - b)
            return diff * 10000
        opp = 2 if player == 1 else 1
        s = 0
        for r in range(6):
            for c in range(6):
                if self.board[r][c] == player:
                    s += WEIGHTS[r][c]
                elif self.board[r][c] == opp:
                    s -= WEIGHTS[r][c]
        s += 5 * (len(self.legal_moves(player)) - len(self.legal_moves(opp)))
        return s

    def best_move(self, depth: int = 3) -> Tuple[int, int]:
        if self.turn == 0:
            raise ValueError("Game is over")
        if not isinstance(depth, int) or isinstance(depth, bool) or depth < 1:
            raise ValueError("depth must be >= 1")
        moves = self.legal_moves()
        if not moves:
            raise ValueError("No legal moves")
        me = self.turn

        def alphabeta(state: ReversiGame, d: int, alpha: int, beta: int) -> int:
            if d == 0 or state.turn == 0:
                return state.evaluate(me)
            mvs = state.legal_moves()
            if state.turn == me:
                val = -10**9
                for mr, mc in mvs:
                    nxt = state.clone()
                    nxt.play(mr, mc)
                    val = max(val, alphabeta(nxt, d - 1, alpha, beta))
                    alpha = max(alpha, val)
                    if alpha >= beta:
                        break
                return val
            val = 10**9
            for mr, mc in mvs:
                nxt = state.clone()
                nxt.play(mr, mc)
                val = min(val, alphabeta(nxt, d - 1, alpha, beta))
                beta = min(beta, val)
                if alpha >= beta:
                    break
            return val

        best_m = moves[0]
        best_v = -10**9
        for mr, mc in moves:
            nxt = self.clone()
            nxt.play(mr, mc)
            v = alphabeta(nxt, depth - 1, -10**9, 10**9)
            if v > best_v:
                best_v = v
                best_m = (mr, mc)
        return best_m
