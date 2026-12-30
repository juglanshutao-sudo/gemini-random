"""Wireworld 4-State Cellular Automaton (0=Empty, 1=Head, 2=Tail, 3=Conductor)."""
EMPTY, HEAD, TAIL, COND = 0, 1, 2, 3

def step_wireworld(grid: list[list[int]]) -> list[list[int]]:
    h, w = len(grid), len(grid[0])
    nxt = [[EMPTY] * w for _ in range(h)]
    for r in range(h):
        for c in range(w):
            v = grid[r][c]
            if v == EMPTY:
                nxt[r][c] = EMPTY
            elif v == HEAD:
                nxt[r][c] = TAIL
            elif v == TAIL:
                nxt[r][c] = COND
            elif v == COND:
                heads = 0
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if dr == 0 and dc == 0:
                            continue
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] == HEAD:
                            heads += 1
                nxt[r][c] = HEAD if heads in (1, 2) else COND
    return nxt

def make_clock_loop() -> list[list[int]]:
    # 3x5 minimal Wireworld clock loop (period 10)
    g = [[EMPTY] * 5 for _ in range(3)]
    g[0] = [EMPTY, COND, COND, COND, EMPTY]
    g[1] = [COND, EMPTY, EMPTY, EMPTY, COND]
    g[2] = [EMPTY, HEAD, TAIL, COND, EMPTY]
    return g
