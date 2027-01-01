"""Connect Four 64-bit Bitboard + Negamax Alpha-Beta Engine (P11).

Layout: 7 columns x 6 rows + 1 sentinel bit per column (stride = 7 bits/col, 49 bits total).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

COLS = 7
ROWS = 6
STRIDE = 7
COL_ORDER = (3, 2, 4, 1, 5, 0, 6)


def has_won(bb: int) -> bool:
    """O(1) bitshift 4-in-a-row detection across all 4 directions."""
    # Horizontal (stride 7), Vertical (stride 1), Diag / (stride 6), Diag \ (stride 8)
    for shift in (1, 7, 6, 8):
        m = bb & (bb >> shift)
        if m & (m >> (2 * shift)):
            return True
    return False


class ConnectFourBoard:
    def __init__(self) -> None:
        self.current = 0
        self.mask = 0
        self.moves = 0

    def clone(self) -> "ConnectFourBoard":
        b = ConnectFourBoard()
        b.current = self.current
        b.mask = self.mask
        b.moves = self.moves
        return b

    def can_play(self, col: int) -> bool:
        if not (0 <= col < COLS):
            return False
        top_bit = 1 << (col * STRIDE + ROWS - 1)
        return (self.mask & top_bit) == 0

    def play(self, col: int) -> bool:
        """Play disc in column; returns True if this move wins immediately."""
        if not self.can_play(col):
            raise ValueError(f"Column {col} is full or invalid")
        self.current ^= self.mask
        self.mask |= self.mask + (1 << (col * STRIDE))
        self.moves += 1
        played_bb = self.current ^ self.mask
        return has_won(played_bb)

    def legal_moves(self) -> List[int]:
        return [c for c in COL_ORDER if self.can_play(c)]

    def is_draw(self) -> bool:
        return self.moves >= COLS * ROWS

    def evaluate(self) -> int:
        """Fast heuristic: center column control + open 2/3-in-a-row threats."""
        opp = self.current ^ self.mask
        center_mask = 0x3F << (3 * STRIDE)
        score = 4 * ((self.current & center_mask).bit_count() - (opp & center_mask).bit_count())
        for shift in (1, 7, 6, 8):
            my2 = self.current & (self.current >> shift)
            op2 = opp & (opp >> shift)
            score += 3 * (my2.bit_count() - op2.bit_count())
        return score

    def best_move(self, depth: int = 5) -> Tuple[Optional[int], int]:
        legal = self.legal_moves()
        if not legal:
            return None, 0

        # Immediate winning move check
        for c in legal:
            nxt = self.clone()
            if nxt.play(c):
                return c, 10000 - self.moves

        best_col = legal[0]
        best_score = -1000000
        alpha, beta = -1000000, 1000000

        for c in legal:
            nxt = self.clone()
            nxt.play(c)
            sc = -self._negamax(nxt, depth - 1, -beta, -alpha)
            if sc > best_score:
                best_score = sc
                best_col = c
            if sc > alpha:
                alpha = sc
        return best_col, best_score

    def _negamax(self, board: "ConnectFourBoard", depth: int, alpha: int, beta: int) -> int:
        if board.is_draw():
            return 0
        legal = board.legal_moves()
        for c in legal:
            nxt = board.clone()
            if nxt.play(c):
                return 10000 - board.moves
        if depth <= 0:
            return board.evaluate()
        best = -1000000
        for c in legal:
            nxt = board.clone()
            nxt.play(c)
            sc = -self._negamax(nxt, depth - 1, -beta, -alpha)
            if sc > best:
                best = sc
            if best > alpha:
                alpha = best
            if alpha >= beta:
                break
        return best
