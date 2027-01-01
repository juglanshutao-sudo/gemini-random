"""Quoridor 9x9 board game engine V2 with BFS wall-legality check and 1-ply heuristic AI."""

from __future__ import annotations
from collections import deque


def _chk_int(v: object, name: str) -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise TypeError(f"{name} must be an integer (not bool/float).")
    return v


class QuoridorGame:
    def __init__(self, size: int = 9, walls_per_player: int = 10):
        size = _chk_int(size, "size")
        walls_per_player = _chk_int(walls_per_player, "walls_per_player")
        if size < 5 or size % 2 == 0:
            raise ValueError("Board size must be an odd integer >= 5.")
        if walls_per_player < 0:
            raise ValueError("walls_per_player must be >= 0.")
        self.size = size
        mid = size // 2
        self.pawns = [(size - 1, mid), (0, mid)]
        self.walls_left = [walls_per_player, walls_per_player]
        self.h_walls: set[tuple[int, int]] = set()
        self.v_walls: set[tuple[int, int]] = set()
        self.turn = 0

    def is_blocked(self, r1: int, c1: int, r2: int, c2: int) -> bool:
        if r1 == r2:
            c = min(c1, c2)
            return (r1, c) in self.v_walls or (r1 - 1, c) in self.v_walls
        if c1 == c2:
            r = min(r1, r2)
            return (r, c1) in self.h_walls or (r, c1 - 1) in self.h_walls
        return True

    def shortest_path_len(self, player: int) -> int:
        goal_row = 0 if player == 0 else self.size - 1
        sr, sc = self.pawns[player]
        q = deque([(sr, sc, 0)])
        seen = {(sr, sc)}
        while q:
            r, c, d = q.popleft()
            if r == goal_row:
                return d
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.size and 0 <= nc < self.size and (nr, nc) not in seen:
                    if not self.is_blocked(r, c, nr, nc):
                        seen.add((nr, nc))
                        q.append((nr, nc, d + 1))
        return -1

    def legal_pawn_moves(self, player: int) -> list[tuple[int, int]]:
        r, c = self.pawns[player]
        opp = self.pawns[1 - player]
        moves = []
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if not (0 <= nr < self.size and 0 <= nc < self.size) or self.is_blocked(r, c, nr, nc):
                continue
            if (nr, nc) == opp:
                jr, jc = nr + dr, nc + dc
                if 0 <= jr < self.size and 0 <= jc < self.size and not self.is_blocked(nr, nc, jr, jc):
                    moves.append((jr, jc))
                else:
                    for sdr, sdc in ((-dc, dr), (dc, -dr)):
                        sr, sc = nr + sdr, nc + sdc
                        if 0 <= sr < self.size and 0 <= sc < self.size and not self.is_blocked(nr, nc, sr, sc):
                            moves.append((sr, sc))
            else:
                moves.append((nr, nc))
        return moves

    def can_place_wall(self, orient: str, r: int, c: int) -> bool:
        if isinstance(r, bool) or isinstance(c, bool) or not isinstance(r, int) or not isinstance(c, int):
            return False
        if self.walls_left[self.turn] <= 0:
            return False
        if not (0 <= r < self.size - 1 and 0 <= c < self.size - 1):
            return False
        if orient == "H":
            if (r, c) in self.h_walls or (r, c - 1) in self.h_walls or (r, c + 1) in self.h_walls or (r, c) in self.v_walls:
                return False
            self.h_walls.add((r, c))
            ok = self.shortest_path_len(0) >= 0 and self.shortest_path_len(1) >= 0
            self.h_walls.remove((r, c))
            return ok
        if orient == "V":
            if (r, c) in self.v_walls or (r - 1, c) in self.v_walls or (r + 1, c) in self.v_walls or (r, c) in self.h_walls:
                return False
            self.v_walls.add((r, c))
            ok = self.shortest_path_len(0) >= 0 and self.shortest_path_len(1) >= 0
            self.v_walls.remove((r, c))
            return ok
        return False

    def move_pawn(self, r: int, c: int) -> None:
        r = _chk_int(r, "r")
        c = _chk_int(c, "c")
        if (r, c) not in self.legal_pawn_moves(self.turn):
            raise ValueError(f"Illegal pawn move: {(r, c)}")
        self.pawns[self.turn] = (r, c)
        self.turn = 1 - self.turn

    def place_wall(self, orient: str, r: int, c: int) -> None:
        r = _chk_int(r, "r")
        c = _chk_int(c, "c")
        if not self.can_place_wall(orient, r, c):
            raise ValueError(f"Illegal wall placement: {(orient, r, c)}")
        (self.h_walls if orient == "H" else self.v_walls).add((r, c))
        self.walls_left[self.turn] -= 1
        self.turn = 1 - self.turn

    def winner(self) -> int | None:
        if self.pawns[0][0] == 0:
            return 0
        if self.pawns[1][0] == self.size - 1:
            return 1
        return None

    def choose_ai_move(self) -> tuple:
        p = self.turn
        moves = self.legal_pawn_moves(p)
        if not moves:
            raise ValueError("No legal pawn moves available.")
        best_score = -10**9
        best_action: tuple = ("M", moves[0])
        for nr, nc in moves:
            old = self.pawns[p]
            self.pawns[p] = (nr, nc)
            sc = self.shortest_path_len(1 - p) - self.shortest_path_len(p)
            self.pawns[p] = old
            if sc > best_score:
                best_score = sc
                best_action = ("M", (nr, nc))
        if self.walls_left[p] > 0:
            opr, opc = self.pawns[1 - p]
            for orient in ("H", "V"):
                for dr in (-1, 0):
                    for dc in (-1, 0):
                        wr, wc = opr + dr, opc + dc
                        if self.can_place_wall(orient, wr, wc):
                            target = self.h_walls if orient == "H" else self.v_walls
                            target.add((wr, wc))
                            sc = (self.shortest_path_len(1 - p) - self.shortest_path_len(p)) - 0.1
                            target.remove((wr, wc))
                            if sc > best_score:
                                best_score = sc
                                best_action = ("W", (orient, wr, wc))
        return best_action
