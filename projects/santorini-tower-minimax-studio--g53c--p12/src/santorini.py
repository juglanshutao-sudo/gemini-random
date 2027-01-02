"""Santorini 5x5 3D Tower-Building Board Game Engine & True Alpha-Beta Minimax AI."""
from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class SantoriniState:
    levels: Tuple[Tuple[int, ...], ...]
    workers: Tuple[Tuple[Tuple[int, int], Tuple[int, int]], Tuple[Tuple[int, int], Tuple[int, int]]]
    turn: int = 0

    @staticmethod
    def initial() -> "SantoriniState":
        lv = tuple((0,) * 5 for _ in range(5))
        return SantoriniState(lv, (((1, 1), (3, 3)), ((1, 3), (3, 1))), 0)

    def _occupied(self) -> set:
        return {self.workers[0][0], self.workers[0][1], self.workers[1][0], self.workers[1][1]}

    def _climbed_winner(self) -> Optional[int]:
        for p in (0, 1):
            for r, c in self.workers[p]:
                if self.levels[r][c] == 3:
                    return p
        return None

    def winner(self) -> Optional[int]:
        cw = self._climbed_winner()
        if cw is not None:
            return cw
        if not self.legal_moves():
            return 1 - self.turn
        return None

    def legal_moves(self) -> List[Tuple[int, Tuple[int, int], Tuple[int, int]]]:
        if self._climbed_winner() is not None:
            return []
        occ = self._occupied()
        moves = []
        for wi, (r, c) in enumerate(self.workers[self.turn]):
            cur_h = self.levels[r][c]
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r + dr, c + dc
                    if not (0 <= nr < 5 and 0 <= nc < 5):
                        continue
                    if (nr, nc) in occ or self.levels[nr][nc] >= 4 or self.levels[nr][nc] > cur_h + 1:
                        continue
                    if self.levels[nr][nc] == 3:
                        moves.append((wi, (nr, nc), (r, c)))
                        continue
                    new_occ = (occ - {(r, c)}) | {(nr, nc)}
                    for bdr in (-1, 0, 1):
                        for bdc in (-1, 0, 1):
                            if bdr == 0 and bdc == 0:
                                continue
                            br, bc = nr + bdr, nc + bdc
                            if 0 <= br < 5 and 0 <= bc < 5 and (br, bc) not in new_occ and self.levels[br][bc] < 4:
                                moves.append((wi, (nr, nc), (br, bc)))
        return moves

    def apply(self, move: Tuple[int, Tuple[int, int], Tuple[int, int]], validate: bool = True) -> "SantoriniState":
        if validate and move not in self.legal_moves():
            raise ValueError(f"illegal move: {move}")
        wi, (nr, nc), (br, bc) = move
        lv = [list(row) for row in self.levels]
        w_list = [list(self.workers[0]), list(self.workers[1])]
        w_list[self.turn][wi] = (nr, nc)
        if lv[nr][nc] < 3:
            lv[br][bc] += 1
        return SantoriniState(
            tuple(tuple(row) for row in lv),
            ((w_list[0][0], w_list[0][1]), (w_list[1][0], w_list[1][1])),
            1 - self.turn,
        )

    def evaluate(self) -> int:
        cw = self._climbed_winner()
        if cw == 0:
            return 10000
        if cw == 1:
            return -10000
        s0 = sum(self.levels[r][c] * 50 + (2 - abs(r - 2)) * 2 + (2 - abs(c - 2)) * 2 for r, c in self.workers[0])
        s1 = sum(self.levels[r][c] * 50 + (2 - abs(r - 2)) * 2 + (2 - abs(c - 2)) * 2 for r, c in self.workers[1])
        return s0 - s1


def best_move(state: SantoriniState, depth: int = 2):
    if isinstance(depth, bool) or not isinstance(depth, int) or depth < 1:
        raise ValueError("depth must be >= 1")
    moves = state.legal_moves()
    if not moves:
        return None

    def ordered(st: SantoriniState, mvs: list) -> list:
        # Prioritize climbing, domes on level 3 (blocking!), and central builds
        def key(mv):
            _, (nr, nc), (br, bc) = mv
            return (st.levels[nr][nc] == 3, st.levels[br][bc] == 3, st.levels[nr][nc], st.levels[br][bc])
        return sorted(mvs, key=key, reverse=True)

    def alphabeta(st: SantoriniState, d: int, alpha: int, beta: int) -> int:
        cw = st._climbed_winner()
        if cw is not None:
            return (10000 + d) if cw == 0 else (-10000 - d)
        mvs = st.legal_moves()
        if not mvs:
            return (-10000 - d) if st.turn == 0 else (10000 + d)
        if d == 0:
            return st.evaluate()
        cand = ordered(st, mvs)[:24]
        if st.turn == 0:
            val = -10**9
            for mv in cand:
                val = max(val, alphabeta(st.apply(mv, validate=False), d - 1, alpha, beta))
                alpha = max(alpha, val)
                if alpha >= beta:
                    break
            return val
        val = 10**9
        for mv in cand:
            val = min(val, alphabeta(st.apply(mv, validate=False), d - 1, alpha, beta))
            beta = min(beta, val)
            if alpha >= beta:
                break
        return val

    cand = ordered(state, moves)[:32]
    best = cand[0]
    if state.turn == 0:
        best_v = -10**9
        for mv in cand:
            v = alphabeta(state.apply(mv, validate=False), depth - 1, -10**9, 10**9)
            if v > best_v:
                best_v, best = v, mv
    else:
        best_v = 10**9
        for mv in cand:
            v = alphabeta(state.apply(mv, validate=False), depth - 1, -10**9, 10**9)
            if v < best_v:
                best_v, best = v, mv
    return best
