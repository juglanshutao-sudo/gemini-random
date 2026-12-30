"""2D FDTD Acoustic/EM Wave Equation Engine with Mur 1st-Order Absorbing Boundaries."""
import numpy as np


class WaveFDTD2D:
    def __init__(self, nx: int = 120, ny: int = 120, c: float = 1.0, dx: float = 1.0, dt: float = 0.5, damping: float = 0.001):
        cfl = c * dt / dx
        if cfl > 1.0 / np.sqrt(2.0):
            raise ValueError(f"CFL condition violated: c*dt/dx={cfl:.4f} > {1.0/np.sqrt(2.0):.4f}")
        self.nx = nx
        self.ny = ny
        self.c = c
        self.dx = dx
        self.dt = dt
        self.cfl = cfl
        self.cfl2 = cfl * cfl
        self.damping = damping
        self.u_prev = np.zeros((ny, nx), dtype=np.float64)
        self.u_curr = np.zeros((ny, nx), dtype=np.float64)
        self.u_next = np.zeros((ny, nx), dtype=np.float64)
        self.wall = np.zeros((ny, nx), dtype=bool)
        self.step_count = 0

    def add_double_slit(self, x_wall: int, slit_sep: int = 16, slit_width: int = 6):
        self.wall[:, x_wall:x_wall + 2] = True
        cy = self.ny // 2
        s1 = cy - slit_sep // 2
        s2 = cy + slit_sep // 2
        self.wall[s1 - slit_width // 2:s1 + slit_width // 2, x_wall:x_wall + 2] = False
        self.wall[s2 - slit_width // 2:s2 + slit_width // 2, x_wall:x_wall + 2] = False

    def step(self, sources=None):
        u = self.u_curr
        up = self.u_prev
        un = self.u_next
        lap = (u[1:-1, 2:] + u[1:-1, :-2] + u[2:, 1:-1] + u[:-2, 1:-1] - 4.0 * u[1:-1, 1:-1])
        un[1:-1, 1:-1] = (2.0 * u[1:-1, 1:-1] - up[1:-1, 1:-1] + self.cfl2 * lap) * (1.0 - self.damping)

        # Mur 1st-order absorbing boundary conditions
        k = (self.cfl - 1.0) / (self.cfl + 1.0)
        un[0, :] = u[1, :] + k * (un[1, :] - u[0, :])
        un[-1, :] = u[-2, :] + k * (un[-2, :] - u[-1, :])
        un[:, 0] = u[:, 1] + k * (un[:, 1] - u[:, 0])
        un[:, -1] = u[:, -2] + k * (un[:, -2] - u[:, -1])

        if sources:
            t = self.step_count * self.dt
            for sx, sy, freq, amp in sources:
                un[sy, sx] = amp * np.sin(2.0 * np.pi * freq * t)

        un[self.wall] = 0.0
        self.u_prev, self.u_curr, self.u_next = self.u_curr, self.u_next, self.u_prev
        self.step_count += 1
        return self.u_curr

    def energy(self) -> float:
        return float(np.sum(self.u_curr ** 2))
