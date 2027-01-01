"""Mancala / Kalah (6, 4) Exact-Rule Minimax Alpha-Beta Engine (P12).

Board layout (14 slots):
- Player 0 pits: 0..5, Player 0 store: 6
- Player 1 pits: 7..12, Player 1 store: 13
"""
from __future__ import annotations

from typing import List, Optional, Tuple


class KalahState:
    def __init__(self, pits: Optional[List[int]] = None, turn: int = 0) -> None:
        self.pits: List[int] = list(pits) if pits is not None else [4, 4, 4, 4, 4, 4, 0, 4, 4, 4, 4, 4, 4, 0]
        self.turn: int = turn

    def clone(self) -> "KalahState":
        return KalahState(self.pits, self.turn)

    def legal_moves(self) -> List[int]:
        base = 0 if self.turn == 0 else 7
        return [i for i in range(base, base + 6) if self.pits[i] > 0]

    def is_terminal(self) -> bool:
        return sum(self.pits[0:6]) == 0 or sum(self.pits[7:13]) == 0

    def finalize_sweep(self) -> None:
        if sum(self.pits[0:6]) == 0:
            self.pits[13] += sum(self.pits[7:13])
            for i in range(7, 13):
                self.pits[i] = 0
        elif sum(self.pits[7:13]) == 0:
            self.pits[6] += sum(self.pits[0:6])
            for i in range(0, 6):
                self.pits[i] = 0

    def apply_move(self, pit: int) -> bool:
        """Apply move from pit; returns True if player earns an extra turn."""
        if pit not in self.legal_moves():
            raise ValueError(f"Illegal pit {pit} for player {self.turn}")
        stones = self.pits[pit]
        self.pits[pit] = 0
        own_store = 6 if self.turn == 0 else 13
        opp_store = 13 if self.turn == 0 else 6
        idx = pit
        while stones > 0:
            idx = (idx + 1) % 14
            if idx == opp_store:
                continue
            self.pits[idx] += 1
            stones -= 1

        extra_turn = (idx == own_store)
        own_start = 0 if self.turn == 0 else 7
        if not extra_turn and own_start <= idx < own_start + 6 and self.pits[idx] == 1:
            opp_idx = 12 - idx
            if self.pits[opp_idx] > 0:
                self.pits[own_store] += self.pits[opp_idx] + 1
                self.pits[opp_idx] = 0
                self.pits[idx] = 0

        if self.is_terminal():
            self.finalize_sweep()
            return False

        if not extra_turn:
            self.turn = 1 - self.turn
        return extra_turn

    def evaluate(self, perspective: int) -> int:
        own_store = 6 if perspective == 0 else 13
        opp_store = 13 if perspective == 0 else 6
        return self.pits[own_store] - self.pits[opp_store]

    def best_move(self, depth: int = 6) -> Tuple[Optional[int], int]:
        legal = self.legal_moves()
        if not legal:
            return None, self.evaluate(self.turn)
        me = self.turn
        best_pit = legal[0]
        best_val = -10000
        alpha, beta = -10000, 10000
        for pit in legal:
            nxt = self.clone()
            nxt.apply_move(pit)
            val = self._minimax(nxt, depth - 1, alpha, beta, me)
            if val > best_val:
                best_val = val
                best_pit = pit
            if val > alpha:
                alpha = val
        return best_pit, best_val

    def _minimax(self, st: "KalahState", depth: int, alpha: int, beta: int, me: int) -> int:
        if st.is_terminal() or depth <= 0:
            if st.is_terminal():
                c = st.clone()
                c.finalize_sweep()
                return c.evaluate(me) * 100
            return st.evaluate(me)
        maximizing = (st.turn == me)
        if maximizing:
            v = -10000
            for pit in st.legal_moves():
                nxt = st.clone()
                nxt.apply_move(pit)
                v = max(v, self._minimax(nxt, depth - 1, alpha, beta, me))
                alpha = max(alpha, v)
                if alpha >= beta:
                    break
            return v
        else:
            v = 10000
            for pit in st.legal_moves():
                nxt = st.clone()
                nxt.apply_move(pit)
                v = min(v, self._minimax(nxt, depth - 1, alpha, beta, me))
                beta = min(beta, v)
                if alpha >= beta:
                    break
            return v
