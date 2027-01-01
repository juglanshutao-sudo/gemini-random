"""2D Damped Wave Equation PDE Ripple Tank Kernel (Explicit FDTD with CFL check)."""
import math


class RippleTank:
    def __init__(self, width: int = 48, height: int = 48, c: float = 0.45, damping: float = 0.992):
        if width < 4 or height < 4:
            raise ValueError("Grid too small")
        if not (0.0 < c <= 1.0 / math.sqrt(2.0)):
            raise ValueError("CFL condition violated: require 0 < c <= 1/sqrt(2)")
        if not (0.0 < damping <= 1.0):
            raise ValueError("Damping must be in (0, 1]")
        self.w, self.h = width, height
        self.c2 = c * c
        self.damping = damping
        self.prev = [[0.0] * width for _ in range(height)]
        self.curr = [[0.0] * width for _ in range(height)]
        self.walls = [[False] * width for _ in range(height)]

    def set_wall(self, x: int, y: int, blocked: bool = True) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.walls[y][x] = bool(blocked)
            if blocked:
                self.curr[y][x] = 0.0
                self.prev[y][x] = 0.0

    def pulse(self, x: int, y: int, amp: float = 1.0) -> None:
        if 1 <= x < self.w - 1 and 1 <= y < self.h - 1 and not self.walls[y][x]:
            self.curr[y][x] += amp

    def step(self) -> None:
        nxt = [[0.0] * self.w for _ in range(self.h)]
        c2, d = self.c2, self.damping
        for y in range(1, self.h - 1):
            for x in range(1, self.w - 1):
                if self.walls[y][x]:
                    continue
                lap = self.curr[y - 1][x] + self.curr[y + 1][x] + self.curr[y][x - 1] + self.curr[y][x + 1] - 4.0 * self.curr[y][x]
                nxt[y][x] = (2.0 * self.curr[y][x] - self.prev[y][x] + c2 * lap) * d
        self.prev, self.curr = self.curr, nxt

    def energy(self) -> float:
        return sum(v * v for row in self.curr for v in row)
