"""15x15 Gomoku (Five-in-a-Row) engine with candidate-window Alpha-Beta AI."""

DIRS = ((1, 0), (0, 1), (1, 1), (1, -1))


class GomokuBoard:
    def __init__(self, size: int = 15):
        if isinstance(size, bool) or not isinstance(size, int) or size < 5:
            raise ValueError("size must be int >= 5")
        self.size = size
        self.grid = [[0] * size for _ in range(size)]
        self.turn = 1
        self.winner_player = 0
        self.moves_played = 0

    def winner(self) -> int:
        return self.winner_player

    def is_over(self) -> bool:
        return self.winner_player != 0 or self.moves_played >= self.size * self.size

    def _check_win(self, r: int, c: int, player: int) -> bool:
        n = self.size
        for dr, dc in DIRS:
            cnt = 1
            for sgn in (1, -1):
                nr, nc = r + dr * sgn, c + dc * sgn
                while 0 <= nr < n and 0 <= nc < n and self.grid[nr][nc] == player:
                    cnt += 1
                    nr += dr * sgn
                    nc += dc * sgn
            if cnt >= 5:
                return True
        return False

    def play(self, r: int, c: int) -> int:
        if self.is_over():
            raise ValueError("Game is already over")
        if isinstance(r, bool) or isinstance(c, bool) or not isinstance(r, int) or not isinstance(c, int):
            raise ValueError('Coordinates must be integers')
        if not (0 <= r < self.size and 0 <= c < self.size) or self.grid[r][c] != 0:
            raise ValueError("Illegal move")
        p = self.turn
        self.grid[r][c] = p
        self.moves_played += 1
        if self._check_win(r, c, p):
            self.winner_player = p
        else:
            self.turn = -p
        return self.winner_player

    def candidate_moves(self, radius: int = 2) -> list[tuple[int, int]]:
        if self.is_over():
            return []
        if self.moves_played == 0:
            mid = self.size // 2
            return [(mid, mid)]
        n = self.size
        cands = set()
        for r in range(n):
            for c in range(n):
                if self.grid[r][c] != 0:
                    for dr in range(-radius, radius + 1):
                        for dc in range(-radius, radius + 1):
                            nr, nc = r + dr, c + dc
                            if 0 <= nr < n and 0 <= nc < n and self.grid[nr][nc] == 0:
                                cands.add((nr, nc))
        return sorted(cands)

    def _score_player(self, player: int) -> int:
        n = self.size
        g = self.grid
        score = 0
        for r in range(n):
            for c in range(n):
                if g[r][c] != player:
                    continue
                for dr, dc in DIRS:
                    pr, pc = r - dr, c - dc
                    if 0 <= pr < n and 0 <= pc < n and g[pr][pc] == player:
                        continue
                    length = 0
                    nr, nc = r, c
                    while 0 <= nr < n and 0 <= nc < n and g[nr][nc] == player:
                        length += 1
                        nr += dr
                        nc += dc
                    open_ends = 0
                    if 0 <= pr < n and 0 <= pc < n and g[pr][pc] == 0:
                        open_ends += 1
                    if 0 <= nr < n and 0 <= nc < n and g[nr][nc] == 0:
                        open_ends += 1
                    if length >= 5:
                        score += 1000000
                    elif length == 4:
                        score += 50000 if open_ends == 2 else (5000 if open_ends == 1 else 0)
                    elif length == 3:
                        score += 2000 if open_ends == 2 else (200 if open_ends == 1 else 0)
                    elif length == 2:
                        score += 100 if open_ends == 2 else (15 if open_ends == 1 else 0)
        return score

    def evaluate(self, perspective: int) -> int:
        if self.winner_player == perspective:
            return 10000000
        if self.winner_player == -perspective:
            return -10000000
        return self._score_player(perspective) - self._score_player(-perspective)

    def best_move(self, depth: int = 2) -> tuple[int, int] | None:
        if self.is_over():
            return None
        cands = self.candidate_moves(radius=1)
        if not cands:
            return None
        me = self.turn

        # Immediate win / block check
        for r, c in cands:
            self.grid[r][c] = me
            win = self._check_win(r, c, me)
            self.grid[r][c] = 0
            if win:
                return (r, c)
        for r, c in cands:
            self.grid[r][c] = -me
            opp_win = self._check_win(r, c, -me)
            self.grid[r][c] = 0
            if opp_win:
                return (r, c)

        def ab(d: int, alpha: int, beta: int, player: int) -> int:
            if d == 0 or self.is_over():
                return self.evaluate(me)
            moves = self.candidate_moves(radius=1)[:12]
            if player == me:
                val = -10**9
                for r, c in moves:
                    self.grid[r][c] = player
                    self.moves_played += 1
                    w = player if self._check_win(r, c, player) else 0
                    old_w = self.winner_player
                    self.winner_player = w
                    val = max(val, ab(d - 1, alpha, beta, -player))
                    self.winner_player = old_w
                    self.moves_played -= 1
                    self.grid[r][c] = 0
                    alpha = max(alpha, val)
                    if alpha >= beta:
                        break
                return val
            else:
                val = 10**9
                for r, c in moves:
                    self.grid[r][c] = player
                    self.moves_played += 1
                    w = player if self._check_win(r, c, player) else 0
                    old_w = self.winner_player
                    self.winner_player = w
                    val = min(val, ab(d - 1, alpha, beta, -player))
                    self.winner_player = old_w
                    self.moves_played -= 1
                    self.grid[r][c] = 0
                    beta = min(beta, val)
                    if alpha >= beta:
                        break
                return val

        best_m = cands[0]
        best_v = -10**9
        for r, c in cands[:14]:
            self.grid[r][c] = me
            self.moves_played += 1
            v = ab(max(0, depth - 1), -10**9, 10**9, -me)
            self.moves_played -= 1
            self.grid[r][c] = 0
            if v > best_v:
                best_v = v
                best_m = (r, c)
        return best_m
