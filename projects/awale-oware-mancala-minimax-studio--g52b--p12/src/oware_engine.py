"""Oware / Awale Mancala Engine with Grand-Slam Anti-Starvation Rule & Alpha-Beta Minimax AI."""


class OwareState:
    def __init__(self, pits: list[int] | None = None, scores: list[int] | None = None, turn: int = 0):
        self.pits = list(pits) if pits is not None else [4] * 12
        if len(self.pits) != 12 or any(isinstance(p, bool) or not isinstance(p, int) or p < 0 for p in self.pits):
            raise ValueError("Invalid pits")
        self.scores = list(scores) if scores is not None else [0, 0]
        if len(self.scores) != 2 or any(isinstance(s, bool) or not isinstance(s, int) or s < 0 for s in self.scores):
            raise ValueError("Invalid scores")
        if isinstance(turn, bool) or turn not in (0, 1):
            raise ValueError("turn must be 0 or 1")
        self.turn = turn

    def _side(self, player: int) -> range:
        return range(0, 6) if player == 0 else range(6, 12)

    def legal_moves(self) -> list[int]:
        own = [i for i in self._side(self.turn) if self.pits[i] > 0]
        opp_sum = sum(self.pits[i] for i in self._side(1 - self.turn))
        if opp_sum > 0:
            return own
        return [i for i in own if self._simulate(i).opp_seeds(self.turn) > 0]

    def opp_seeds(self, player: int) -> int:
        return sum(self.pits[i] for i in self._side(1 - player))

    def _simulate(self, pit: int) -> "OwareState":
        pits = self.pits[:]
        scores = self.scores[:]
        seeds = pits[pit]
        pits[pit] = 0
        pos = pit
        while seeds > 0:
            pos = (pos + 1) % 12
            if pos == pit:
                continue
            pits[pos] += 1
            seeds -= 1
        opp_range = set(self._side(1 - self.turn))
        captured = 0
        cand = pits[:]
        cur = pos
        while cur in opp_range and cand[cur] in (2, 3):
            captured += cand[cur]
            cand[cur] = 0
            cur = (cur - 1) % 12
        if sum(cand[i] for i in opp_range) > 0:
            pits = cand
            scores[self.turn] += captured
        return OwareState(pits, scores, 1 - self.turn)

    def play(self, pit: int) -> "OwareState":
        if isinstance(pit, bool) or not isinstance(pit, int) or pit not in self.legal_moves():
            raise ValueError(f"Illegal move: {pit}")
        return self._simulate(pit)


def best_move(state: OwareState, depth: int = 3) -> int:
    if isinstance(depth, bool) or not isinstance(depth, int) or depth < 1:
        raise ValueError("depth must be an integer >= 1")
    moves = state.legal_moves()
    if not moves:
        raise ValueError("No legal moves")
    me = state.turn

    def ab(st: OwareState, d: int, alpha: float, beta: float) -> float:
        ms = st.legal_moves()
        if d <= 0 or not ms or st.scores[0] >= 25 or st.scores[1] >= 25:
            return float(st.scores[me] - st.scores[1 - me])
        if st.turn == me:
            val = -1e9
            for m in ms:
                val = max(val, ab(st._simulate(m), d - 1, alpha, beta))
                alpha = max(alpha, val)
                if alpha >= beta:
                    break
            return val
        val = 1e9
        for m in ms:
            val = min(val, ab(st._simulate(m), d - 1, alpha, beta))
            beta = min(beta, val)
            if alpha >= beta:
                break
        return val

    return max(moves, key=lambda m: ab(state._simulate(m), depth - 1, -1e9, 1e9))
