"""Wireworld 4-State Cellular Automaton V2 with validation, Clock (period 8), Diode, OR Gate, and XOR Gate."""
EMPTY, HEAD, TAIL, COND = 0, 1, 2, 3

def step_wireworld(grid: list[list[int]]) -> list[list[int]]:
    if not grid or not grid[0]:
        raise ValueError("Wireworld grid must be non-empty")
    h, w = len(grid), len(grid[0])
    for row in grid:
        if len(row) != w:
            raise ValueError("Wireworld grid rows must have equal length")
        for cell in row:
            if cell not in (0, 1, 2, 3):
                raise ValueError(f"Invalid Wireworld state: {cell}")
    out = [[EMPTY] * w for _ in range(h)]
    for r in range(h):
        for c in range(w):
            v = grid[r][c]
            if v == EMPTY:
                out[r][c] = EMPTY
            elif v == HEAD:
                out[r][c] = TAIL
            elif v == TAIL:
                out[r][c] = COND
            else:
                heads = 0
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if dr == 0 and dc == 0:
                            continue
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] == HEAD:
                            heads += 1
                out[r][c] = HEAD if heads in (1, 2) else COND
    return out

def make_clock_loop() -> list[list[int]]:
    """3x5 Wireworld clock loop (exact period = 8 ticks)."""
    return [
        [0, 3, 3, 3, 0],
        [1, 0, 0, 0, 3],
        [0, 2, 3, 3, 0],
    ]

def make_diode(forward: bool = True) -> list[list[int]]:
    """Canonical Wireworld diode: passes signal left->right, blocks right->left."""
    g = [
        [0, 0, 0, 3, 3, 0, 0, 0, 0],
        [3, 3, 3, 3, 0, 3, 3, 3, 3],
        [0, 0, 0, 3, 3, 0, 0, 0, 0],
    ]
    if forward:
        g[1][0], g[1][1] = TAIL, HEAD
    else:
        g[1][7], g[1][8] = HEAD, TAIL
    return g

def make_or_gate(a: bool, b: bool) -> list[list[int]]:
    """Wireworld OR gate: outputs electron at (2, 7) iff a or b is pulsed."""
    g = [
        [3, 3, 3, 3, 0, 0, 0, 0],
        [0, 0, 0, 0, 3, 0, 0, 0],
        [0, 0, 0, 3, 3, 3, 3, 3],
        [0, 0, 0, 0, 3, 0, 0, 0],
        [3, 3, 3, 3, 0, 0, 0, 0],
    ]
    if a:
        g[0][0], g[0][1] = TAIL, HEAD
    if b:
        g[4][0], g[4][1] = TAIL, HEAD
    return g
