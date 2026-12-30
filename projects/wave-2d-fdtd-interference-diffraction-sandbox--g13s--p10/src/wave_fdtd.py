"""2D FDTD Acoustic/EM Wave Equation Engine with Mur 1st-Order ABC + Diagonal Corner Updates + Detector Intensity."""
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
        self.intensity = np.zeros((ny, nx), dtype=np.float64)
        self.wall = np.zeros((ny, nx), dtype=bool)
        self.step_count = 0

    def add_double_slit(self, x_wall: int, slit_sep: int = 16, slit_width: int = 6):
        if not (2 <= x_wall < self.nx - 3):
            raise ValueError("x_wall out of bounds")
        self.wall[:, x_wall:x_wall + 2] = True
        cy = self.ny // 2
        s1 = max(1, cy - slit_sep // 2)
        s2 = min(self.ny - 2, cy + slit_sep // 2)
        hw = max(1, slit_width // 2)
        self.wall[max(1, s1 - hw):min(self.ny - 1, s1 + hw), x_wall:x_wall + 2] = False
        self.wall[max(1, s2 - hw):min(self.ny - 1, s2 + hw), x_wall:x_wall + 2] = False

    def step(self, sources=None, soft_source: bool = False):
        u = self.u_curr
        up = self.u_prev
        un = self.u_next
        lap = (u[1:-1, 2:] + u[1:-1, :-2] + u[2:, 1:-1] + u[:-2, 1:-1] - 4.0 * u[1:-1, 1:-1])
        un[1:-1, 1:-1] = (2.0 * u[1:-1, 1:-1] - up[1:-1, 1:-1] + self.cfl2 * lap) * (1.0 - self.damping)

        # Mur 1st-order absorbing boundary conditions on interior edges
        k = (self.cfl - 1.0) / (self.cfl + 1.0)
        un[0, 1:-1] = u[1, 1:-1] + k * (un[1, 1:-1] - u[0, 1:-1])
        un[-1, 1:-1] = u[-2, 1:-1] + k * (un[-2, 1:-1] - u[-1, 1:-1])
        un[1:-1, 0] = u[1:-1, 1] + k * (un[1:-1, 1] - u[1:-1, 0])
        un[1:-1, -1] = u[1:-1, -2] + k * (un[1:-1, -2] - u[1:-1, -1])

        # Diagonal corner Mur updates (cfl / sqrt(2)) preventing corner instability
        kc = (self.cfl / np.sqrt(2.0) - 1.0) / (self.cfl / np.sqrt(2.0) + 1.0)
        un[0, 0] = u[1, 1] + kc * (un[1, 1] - u[0, 0])
        un[0, -1] = u[1, -2] + kc * (un[1, -2] - u[0, -1])
        un[-1, 0] = u[-2, 1] + kc * (un[-2, 1] - u[-1, 0])
        un[-1, -1] = u[-2, -2] + kc * (un[-2, -2] - u[-1, -1])

        un[self.wall] = 0.0
        if sources:
            t = self.step_count * self.dt
            for sx, sy, freq, amp in sources:
                if not self.wall[sy, sx]:
                    val = amp * np.sin(2.0 * np.pi * freq * t)
                    if soft_source:
                        un[sy, sx] += val
                    else:
                        un[sy, sx] = val

        self.u_prev, self.u_curr, self.u_next = self.u_curr, self.u_next, self.u_prev
        self.step_count += 1
        self.intensity += self.u_curr * self.u_curr
        return self.u_curr

    def get_detector_profile(self, x_det: int) -> np.ndarray:
        """Return time-averaged intensity <u^2> along vertical screen x = x_det."""
        return self.intensity[:, x_det] / max(self.step_count, 1)

    def energy(self) -> float:
        return float(np.sum(self.u_curr ** 2))
