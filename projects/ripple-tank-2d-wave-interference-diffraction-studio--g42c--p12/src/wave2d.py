import numpy as np


class RippleTank2D:
    """2D finite-difference wave equation solver with Courant stability and damping validation."""

    def __init__(self, nx: int = 64, ny: int = 64, c: float = 0.4, damping: float = 0.995):
        if not isinstance(nx, int) or not isinstance(ny, int) or nx < 3 or ny < 3:
            raise ValueError("nx and ny must be integers >= 3")
        if c <= 0.0 or c > 0.7071:
            raise ValueError("Courant number c must be in (0, 1/sqrt(2)] for 2D stability")
        if not (0.0 < damping <= 1.0):
            raise ValueError("damping must be in (0, 1]")
        self.nx = nx
        self.ny = ny
        self.c = c
        self.c2 = c * c
        self.damping = damping
        self.u_prev = np.zeros((ny, nx), dtype=np.float64)
        self.u_curr = np.zeros((ny, nx), dtype=np.float64)
        self.wall = np.zeros((ny, nx), dtype=bool)

    def add_impulse(self, x: int, y: int, amplitude: float = 1.0) -> None:
        if 1 <= x < self.nx - 1 and 1 <= y < self.ny - 1 and not self.wall[y, x]:
            self.u_curr[y, x] += amplitude

    def step(self) -> np.ndarray:
        lap = (
            self.u_curr[1:-1, 2:]
            + self.u_curr[1:-1, :-2]
            + self.u_curr[2:, 1:-1]
            + self.u_curr[:-2, 1:-1]
            - 4.0 * self.u_curr[1:-1, 1:-1]
        )
        u_next = np.zeros_like(self.u_curr)
        u_next[1:-1, 1:-1] = (2.0 * self.u_curr[1:-1, 1:-1] - self.u_prev[1:-1, 1:-1] + self.c2 * lap) * self.damping
        u_next[self.wall] = 0.0
        self.u_prev = self.u_curr
        self.u_curr = u_next
        return self.u_curr

    def energy(self) -> float:
        """Discrete wave Hamiltonian: kinetic + discrete spatial gradient potential energy."""
        vel = self.u_curr - self.u_prev
        dx = self.u_curr[:, 1:] - self.u_curr[:, :-1]
        dy = self.u_curr[1:, :] - self.u_curr[:-1, :]
        kinetic = 0.5 * float(np.sum(vel * vel))
        potential = 0.5 * self.c2 * float(np.sum(dx * dx) + np.sum(dy * dy))
        return kinetic + potential
