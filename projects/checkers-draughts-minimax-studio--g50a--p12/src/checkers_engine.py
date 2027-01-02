"""8x8 American Checkers / Draughts engine with mandatory multi-jump captures, kings, and Alpha-Beta AI."""

# Pieces: 1 = Red man (moves up, r-1), 2 = Red king, -1 = Black man (moves down, r+1), -2 = Black king


class CheckersGame:
    def __init__(self):
        self.board = [[0] * 8 for _ in range(8)]
        for r in range(3):
            for c in range(8):
                if (r + c) % 2 == 1:
                    self.board[r][c] = -1
        for r in range(5, 8):
            for c in range(8):
                if (r + c) % 2 == 1:
                    self.board[r][c] = 1
        self.turn = 1
        self.halfmove_clock = 0

    def clone(self) -> "CheckersGame":
        g = CheckersGame.__new__(CheckersGame)
        g.board = [row[:] for row in self.board]
        g.turn = self.turn
        g.halfmove_clock = self.halfmove_clock
        return g

    def _dirs(self, piece: int) -> tuple[tuple[int, int], ...]:
        if abs(piece) == 2:
            return ((-1, -1), (-1, 1), (1, -1), (1, 1))
        return ((-1, -1), (-1, 1)) if piece > 0 else ((1, -1), (1, 1))

    def _capture_chains(self, r: int, c: int, piece: int, board: list[list[int]]) -> list[list[tuple[int, int]]]:
        chains: list[list[tuple[int, int]]] = []
        for dr, dc in self._dirs(piece):
            mr, mc = r + dr, c + dc
            lr, lc = r + 2 * dr, c + 2 * dc
            if 0 <= lr < 8 and 0 <= lc < 8 and board[lr][lc] == 0:
                mid = board[mr][mc]
                if mid != 0 and (mid > 0) != (piece > 0):
                    nb = [row[:] for row in board]
                    nb[r][c] = 0
                    nb[mr][mc] = 0
                    promoted = (piece == 1 and lr == 0) or (piece == -1 and lr == 7)
                    nb[lr][lc] = (2 if piece > 0 else -2) if promoted else piece
                    if promoted:
                        chains.append([(r, c), (lr, lc)])
                    else:
                        sub = self._capture_chains(lr, lc, piece, nb)
                        if sub:
                            for ch in sub:
                                chains.append([(r, c)] + ch)
                        else:
                            chains.append([(r, c), (lr, lc)])
        return chains

    def legal_moves(self) -> list[list[tuple[int, int]]]:
        captures: list[list[tuple[int, int]]] = []
        quiets: list[list[tuple[int, int]]] = []
        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p == 0 or (p > 0) != (self.turn > 0):
                    continue
                chains = self._capture_chains(r, c, p, self.board)
                if chains:
                    captures.extend(chains)
                elif not captures:
                    for dr, dc in self._dirs(p):
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < 8 and 0 <= nc < 8 and self.board[nr][nc] == 0:
                            quiets.append([(r, c), (nr, nc)])
        return captures if captures else quiets

    def winner(self) -> int:
        if not self.legal_moves():
            return -self.turn
        return 0

    def apply_move(self, path: list[tuple[int, int]]) -> None:
        if path not in self.legal_moves():
            raise ValueError(f"Illegal move: {path}")
        r0, c0 = path[0]
        p = self.board[r0][c0]
        self.board[r0][c0] = 0
        for (ra, ca), (rb, cb) in zip(path, path[1:]):
            if abs(rb - ra) == 2:
                self.board[(ra + rb) // 2][(ca + cb) // 2] = 0
        rf, cf = path[-1]
        if p == 1 and rf == 0:
            p = 2
        elif p == -1 and rf == 7:
            p = -2
        self.board[rf][cf] = p
        is_cap = any(abs(rb - ra) == 2 for (ra, _), (rb, _) in zip(path, path[1:]))
        self.halfmove_clock = 0 if (is_cap or abs(p) == 1) else self.halfmove_clock + 1
        self.turn = -self.turn

    def evaluate(self, perspective: int) -> int:
        w = self.winner()
        if w != 0:
            return 100000 if w == perspective else -100000
        score = 0
        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p == 1:
                    score += 100 + (7 - r) * 5
                elif p == 2:
                    score += 175
                elif p == -1:
                    score -= 100 + r * 5
                elif p == -2:
                    score -= 175
        return score if perspective == 1 else -score

    def is_draw(self) -> bool:
        return self.halfmove_clock >= 80

    def best_move(self, depth: int = 3) -> list[tuple[int, int]] | None:
        if isinstance(depth, bool) or not isinstance(depth, int) or depth < 1:
            raise ValueError('depth must be int >= 1')
        if self.is_draw():
            return None
        moves = self.legal_moves()
        if not moves:
            return None
        me = self.turn

        def ab(state: CheckersGame, d: int, alpha: int, beta: int) -> int:
            if d == 0 or state.winner() != 0:
                return state.evaluate(me)
            ms = state.legal_moves()
            if state.turn == me:
                val = -10**9
                for m in ms:
                    nxt = state.clone()
                    nxt.apply_move(m)
                    val = max(val, ab(nxt, d - 1, alpha, beta))
                    alpha = max(alpha, val)
                    if alpha >= beta:
                        break
                return val
            else:
                val = 10**9
                for m in ms:
                    nxt = state.clone()
                    nxt.apply_move(m)
                    val = min(val, ab(nxt, d - 1, alpha, beta))
                    beta = min(beta, val)
                    if alpha >= beta:
                        break
                return val

        best_m = moves[0]
        best_v = -10**9
        for m in moves:
            nxt = self.clone()
            nxt.apply_move(m)
            v = ab(nxt, max(0, depth - 1), -10**9, 10**9)
            if v > best_v:
                best_v = v
                best_m = m
        return best_m
