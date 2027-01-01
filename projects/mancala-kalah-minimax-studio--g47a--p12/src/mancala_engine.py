"""Mancala / Kalah (6, 4) Exact-Rule Minimax Alpha-Beta Engine (P12 V2)."""
from __future__ import annotations

from typing import List, Optional, Tuple


class KalahState:
    def __init__(self, pits: Optional[List[int]] = None, turn: int = 0) -> None:
        if turn not in (0, 1) or isinstance(turn, bool):
            raise ValueError("turn must be 0 or 1")
        if pits is not None:
            if len(pits) != 14 or any(isinstance(x, bool) or not isinstance(x, int) or x < 0 for x in pits):
                raise ValueError("pits must be 14 non-negative integers")
            self.pits = list(pits)
        else:
            self.pits = [4, 4, 4, 4, 4, 4, 0, 4, 4, 4, 4, 4, 4, 0]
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
        if isinstance(depth, bool) or not isinstance(depth, int) or depth < 1:
            raise ValueError("depth must be an integer >= 1")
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
        if st.is_terminal():
            c = st.clone()
            c.finalize_sweep()
            return c.evaluate(me) * 100
        if depth <= 0:
            return st.evaluate(me)
        if st.turn == me:
            v = -10000
            for pit in st.legal_moves():
                nxt = st.clone()
                nxt.apply_move(pit)
                v = max(v, self._minimax(nxt, depth - 1, alpha, beta, me))
                alpha = max(alpha, v)
                if alpha >= beta:
                    break
            return v
        v = 10000
        for pit in st.legal_moves():
            nxt = st.clone()
            nxt.apply_move(pit)
            v = min(v, self._minimax(nxt, depth - 1, alpha, beta, me))
            beta = min(beta, v)
            if alpha >= beta:
                break
        return v
