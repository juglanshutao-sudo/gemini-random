import numpy as np


class RippleTank2D:
    """2D damped scalar wave equation finite-difference solver with CFL stability check."""

    def __init__(self, nx: int = 64, ny: int = 64, c: float = 0.45, damping: float = 0.995):
        if nx < 4 or ny < 4:
            raise ValueError("Grid dimensions must be >= 4")
        if not (0.0 < c <= 0.7):
            raise ValueError("Wave speed c must satisfy CFL condition 0 < c <= 0.7")
        self.nx = nx
        self.ny = ny
        self.c2 = c * c
        self.damping = damping
        self.u_prev = np.zeros((ny, nx), dtype=np.float64)
        self.u_curr = np.zeros((ny, nx), dtype=np.float64)
        self.wall = np.zeros((ny, nx), dtype=bool)

    def add_impulse(self, r: int, c: int, amp: float = 1.0) -> None:
        if 1 <= r < self.ny - 1 and 1 <= c < self.nx - 1 and not self.wall[r, c]:
            self.u_curr[r, c] += amp

    def step(self) -> np.ndarray:
        lap = (
            self.u_curr[2:, 1:-1]
            + self.u_curr[:-2, 1:-1]
            + self.u_curr[1:-1, 2:]
            + self.u_curr[1:-1, :-2]
            - 4.0 * self.u_curr[1:-1, 1:-1]
        )
        u_next = np.zeros_like(self.u_curr)
        u_next[1:-1, 1:-1] = (2.0 * self.u_curr[1:-1, 1:-1] - self.u_prev[1:-1, 1:-1] + self.c2 * lap) * self.damping
        u_next[self.wall] = 0.0
        self.u_prev, self.u_curr = self.u_curr, u_next
        return self.u_curr

    def energy(self) -> float:
        vel = self.u_curr - self.u_prev
        return float(0.5 * np.sum(vel * vel) + 0.5 * self.c2 * np.sum(self.u_curr * self.u_curr))
