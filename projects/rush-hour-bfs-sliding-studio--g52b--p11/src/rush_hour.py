"""6x6 Rush Hour Sliding-Block Puzzle & Exact Shortest-Path BFS Solver."""
from collections import deque


class RushHourBoard:
    def __init__(self, vehicles: list[tuple[str, int, int, int, str]]):
        # (id, row, col, length, orient 'H'|'V'); red car is 'X'
        self.vehicles = vehicles
        self._validate(vehicles)

    @staticmethod
    def _validate(vehicles):
        occ = set()
        for vid, r, c, ln, ori in vehicles:
            if ori not in ("H", "V") or ln < 2:
                raise ValueError(f"Invalid vehicle {vid}")
            for k in range(ln):
                rr, cc = (r, c + k) if ori == "H" else (r + k, c)
                if not (0 <= rr < 6 and 0 <= cc < 6) or (rr, cc) in occ:
                    raise ValueError(f"Overlap or OOB at {vid}")
                occ.add((rr, cc))

    def solve_bfs(self) -> list[tuple[str, int]] | None:
        init = tuple((r, c) for _, r, c, _, _ in self.vehicles)
        meta = [(vid, ln, ori) for vid, _, _, ln, ori in self.vehicles]
        red_idx = next(i for i, (vid, _, _) in enumerate(meta) if vid == "X")
        q = deque([(init, [])])
        seen = {init}
        while q:
            state, path = q.popleft()
            rr, rc = state[red_idx]
            if rc + meta[red_idx][1] == 6:
                return path
            grid = [[-1] * 6 for _ in range(6)]
            for idx, (r, c) in enumerate(state):
                _, ln, ori = meta[idx]
                for k in range(ln):
                    if ori == "H":
                        grid[r][c + k] = idx
                    else:
                        grid[r + k][c] = idx
            for idx, (r, c) in enumerate(state):
                vid, ln, ori = meta[idx]
                for direction in (-1, 1):
                    step = 1
                    while True:
                        if ori == "H":
                            nc = c + direction * step
                            check_c = nc if direction == -1 else nc + ln - 1
                            if not (0 <= check_c < 6) or grid[r][check_c] != -1:
                                break
                            nxt = state[:idx] + ((r, nc),) + state[idx + 1:]
                        else:
                            nr = r + direction * step
                            check_r = nr if direction == -1 else nr + ln - 1
                            if not (0 <= check_r < 6) or grid[check_r][c] != -1:
                                break
                            nxt = state[:idx] + ((nr, c),) + state[idx + 1:]
                        if nxt not in seen:
                            seen.add(nxt)
                            q.append((nxt, path + [(vid, direction * step)]))
                        step += 1
        return None
