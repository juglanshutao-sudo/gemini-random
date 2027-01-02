"""2D Damped Wave Equation PDE Ripple Tank Kernel (Explicit FDTD with CFL check)."""
import math


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


class RippleTank:
    def __init__(self, width: int = 48, height: int = 48, c: float = 0.45, damping: float = 0.992):
        if isinstance(width, bool) or isinstance(height, bool) or not isinstance(width, int) or not isinstance(height, int) or width < 4 or height < 4:
            raise ValueError("width and height must be integers >= 4")
        if not _is_num(c) or not (0.0 < c <= 1.0 / math.sqrt(2.0)):
            raise ValueError("CFL condition violated: require finite 0 < c <= 1/sqrt(2)")
        if not _is_num(damping) or not (0.0 < damping <= 1.0):
            raise ValueError("Damping must be finite in (0, 1]")
        self.w, self.h = width, height
        self.c2 = float(c) * float(c)
        self.damping = float(damping)
        self.prev = [[0.0] * width for _ in range(height)]
        self.curr = [[0.0] * width for _ in range(height)]
        self.walls = [[False] * width for _ in range(height)]

    def set_wall(self, x: int, y: int, blocked: bool = True) -> None:
        if isinstance(x, bool) or isinstance(y, bool) or not (0 <= x < self.w and 0 <= y < self.h):
            raise IndexError("Wall coordinates out of bounds")
        self.walls[y][x] = bool(blocked)
        if blocked:
            self.curr[y][x] = 0.0
            self.prev[y][x] = 0.0

    def pulse(self, x: int, y: int, amp: float = 1.0) -> None:
        if not _is_num(amp):
            raise ValueError("Pulse amplitude must be finite real number")
        if isinstance(x, bool) or isinstance(y, bool) or not (1 <= x < self.w - 1 and 1 <= y < self.h - 1):
            raise IndexError("Pulse coordinates must be inside interior [1..w-2, 1..h-2]")
        if not self.walls[y][x]:
            self.curr[y][x] += float(amp)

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
