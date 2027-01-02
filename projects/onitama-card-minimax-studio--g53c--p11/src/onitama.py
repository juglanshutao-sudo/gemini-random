"""Onitama 5x5 Board Game Engine & Alpha-Beta Minimax AI."""
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

CARDS: Dict[str, Tuple[Tuple[int, int], ...]] = {
    "Tiger": ((-2, 0), (1, 0)),
    "Dragon": ((-1, -2), (-1, 2), (1, -1), (1, 1)),
    "Frog": ((0, -2), (-1, -1), (1, 1)),
    "Rabbit": ((0, 2), (-1, 1), (1, -1)),
    "Crab": ((0, -2), (0, 2), (-1, 0)),
    "Mantis": ((-1, -1), (-1, 1), (1, 0)),
    "Boar": ((0, -1), (0, 1), (-1, 0)),
    "Crane": ((-1, 0), (1, -1), (1, 1)),
}


@dataclass(frozen=True)
class OnitamaState:
    # board values: 0 empty, 1 P0 student, 2 P0 master, -1 P1 student, -2 P1 master
    board: Tuple[Tuple[int, ...], ...]
    hands: Tuple[Tuple[str, str], Tuple[str, str]]
    side_card: str
    turn: int = 0  # 0 moves upward (-r), 1 moves downward (+r)

    @staticmethod
    def initial(p0_cards=("Tiger", "Crab"), p1_cards=("Dragon", "Crane"), side="Boar") -> "OnitamaState":
        b = [
            [-1, -1, -2, -1, -1],
            [0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0],
            [1, 1, 2, 1, 1],
        ]
        for c in (*p0_cards, *p1_cards, side):
            if c not in CARDS:
                raise ValueError(f"unknown card: {c}")
        if len({*p0_cards, *p1_cards, side}) != 5:
            raise ValueError("5 distinct cards required")
        return OnitamaState(tuple(tuple(r) for r in b), (p0_cards, p1_cards), side, 0)

    def winner(self) -> Optional[int]:
        p0_m = p1_m = False
        for r in range(5):
            for c in range(5):
                v = self.board[r][c]
                if v == 2:
                    p0_m = True
                    if (r, c) == (0, 2):
                        return 0  # Way of the Stream
                elif v == -2:
                    p1_m = True
                    if (r, c) == (4, 2):
                        return 1
        if not p1_m:
            return 0  # Way of the Stone
        if not p0_m:
            return 1
        return None

    def legal_moves(self) -> List[Tuple[str, int, int, int, int]]:
        if self.winner() is not None:
            return []
        sign = 1 if self.turn == 0 else -1
        moves = []
        for card in self.hands[self.turn]:
            for r in range(5):
                for c in range(5):
                    v = self.board[r][c]
                    if v * sign <= 0:
                        continue
                    for dr, dc in CARDS[card]:
                        nr = r + (dr if self.turn == 0 else -dr)
                        nc = c + (dc if self.turn == 0 else -dc)
                        if 0 <= nr < 5 and 0 <= nc < 5 and self.board[nr][nc] * sign <= 0:
                            moves.append((card, r, c, nr, nc))
        return moves

    def apply(self, move: Tuple[str, int, int, int, int]) -> "OnitamaState":
        if move not in self.legal_moves():
            raise ValueError(f"illegal move: {move}")
        card, r, c, nr, nc = move
        grid = [list(row) for row in self.board]
        piece = grid[r][c]
        grid[r][c] = 0
        grid[nr][nc] = piece
        h0, h1 = self.hands
        if self.turn == 0:
            new_h0 = tuple(self.side_card if x == card else x for x in h0)
            new_hands = (new_h0, h1)
        else:
            new_h1 = tuple(self.side_card if x == card else x for x in h1)
            new_hands = (h0, new_h1)
        return OnitamaState(tuple(tuple(row) for row in grid), new_hands, card, 1 - self.turn)

    def evaluate(self) -> int:
        w = self.winner()
        if w == 0:
            return 10000
        if w == 1:
            return -10000
        score = 0
        for r in range(5):
            for c in range(5):
                v = self.board[r][c]
                if v == 1:
                    score += 100 + (4 - r) * 5
                elif v == 2:
                    score += 400 + (4 - r) * 15 - abs(c - 2) * 8
                elif v == -1:
                    score -= 100 + r * 5
                elif v == -2:
                    score -= 400 + r * 15 - abs(c - 2) * 8
        return score


def best_move(state: OnitamaState, depth: int = 3) -> Optional[Tuple[str, int, int, int, int]]:
    if isinstance(depth, bool) or not isinstance(depth, int) or depth < 1:
        raise ValueError("depth must be >= 1")
    moves = state.legal_moves()
    if not moves:
        return None

    def alphabeta(st: OnitamaState, d: int, alpha: int, beta: int) -> int:
        if d == 0 or st.winner() is not None:
            return st.evaluate()
        if st.turn == 0:
            val = -10**9
            for mv in st.legal_moves():
                val = max(val, alphabeta(st.apply(mv), d - 1, alpha, beta))
                alpha = max(alpha, val)
                if alpha >= beta:
                    break
            return val
        val = 10**9
        for mv in st.legal_moves():
            val = min(val, alphabeta(st.apply(mv), d - 1, alpha, beta))
            beta = min(beta, val)
            if alpha >= beta:
                break
        return val

    best = moves[0]
    if state.turn == 0:
        best_val = -10**9
        for mv in moves:
            v = alphabeta(state.apply(mv), depth - 1, -10**9, 10**9)
            if v > best_val:
                best_val, best = v, mv
    else:
        best_val = 10**9
        for mv in moves:
            v = alphabeta(state.apply(mv), depth - 1, -10**9, 10**9)
            if v < best_val:
                best_val, best = v, mv
    return best
