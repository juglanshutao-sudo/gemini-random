"""Pure-Python 2D Gray-Scott Reaction-Diffusion PDE stepper (V2 hardened: CFL stability & strict validation)."""

import math

PRESETS = {
    "mitosis": {"f": 0.0367, "k": 0.0649, "du": 0.16, "dv": 0.08},
    "coral": {"f": 0.0545, "k": 0.0620, "du": 0.16, "dv": 0.08},
    "labyrinth": {"f": 0.0290, "k": 0.0570, "du": 0.16, "dv": 0.08},
    "spots": {"f": 0.0300, "k": 0.0620, "du": 0.16, "dv": 0.08},
}


class GrayScottGrid:
    def __init__(self, width: int = 48, height: int = 48, du: float = 0.16, dv: float = 0.08, f: float = 0.0545, k: float = 0.062):
        for name, val in (("width", width), ("height", height)):
            if isinstance(val, bool) or not isinstance(val, int) or val < 4:
                raise ValueError(f"{name} must be int >= 4")
        for name, val in (("du", du), ("dv", dv), ("f", f), ("k", k)):
            if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val) or val < 0:
                raise ValueError(f"{name} must be finite non-negative number")
        self.w = width
        self.h = height
        self.du = float(du)
        self.dv = float(dv)
        self.f = float(f)
        self.k = float(k)
        self.u = [[1.0] * width for _ in range(height)]
        self.v = [[0.0] * width for _ in range(height)]

    def seed_square(self, cx: int, cy: int, radius: int = 3) -> None:
        for name, val in (("cx", cx), ("cy", cy), ("radius", radius)):
            if isinstance(val, bool) or not isinstance(val, int):
                raise ValueError(f"{name} must be int")
        if radius < 0:
            raise ValueError("radius must be >= 0")
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                r = (cy + dy) % self.h
                c = (cx + dx) % self.w
                self.u[r][c] = 0.50
                self.v[r][c] = 0.25

    def step(self, dt: float = 1.0) -> None:
        if isinstance(dt, bool) or not isinstance(dt, (int, float)) or not math.isfinite(dt) or dt <= 0:
            raise ValueError("dt must be positive finite number")
        if dt * max(self.du, self.dv) > 0.25:
            raise ValueError("Explicit Euler CFL condition violated: require dt * max(du, dv) <= 0.25")
        h, w = self.h, self.w
        u, v = self.u, self.v
        nu = [[0.0] * w for _ in range(h)]
        nv = [[0.0] * w for _ in range(h)]
        du, dv, f, k = self.du, self.dv, self.f, self.k
        for r in range(h):
            rm = (r - 1) % h
            rp = (r + 1) % h
            ur, urm, urp = u[r], u[rm], u[rp]
            vr, vrm, vrp = v[r], v[rm], v[rp]
            for c in range(w):
                cm = (c - 1) % w
                cp = (c + 1) % w
                lu = (0.2 * (ur[cm] + ur[cp] + urm[c] + urp[c])
                      + 0.05 * (urm[cm] + urm[cp] + urp[cm] + urp[cp]) - ur[c])
                lv = (0.2 * (vr[cm] + vr[cp] + vrm[c] + vrp[c])
                      + 0.05 * (vrm[cm] + vrm[cp] + vrp[cm] + vrp[cp]) - vr[c])
                uvv = ur[c] * vr[c] * vr[c]
                u_next = ur[c] + (du * lu - uvv + f * (1.0 - ur[c])) * dt
                v_next = vr[c] + (dv * lv + uvv - (f + k) * vr[c]) * dt
                nu[r][c] = 0.0 if u_next < 0.0 else (1.0 if u_next > 1.0 else u_next)
                nv[r][c] = 0.0 if v_next < 0.0 else (1.0 if v_next > 1.0 else v_next)
        self.u, self.v = nu, nv

    def telemetry(self) -> dict:
        n = self.w * self.h
        return {
            "u_mean": round(sum(sum(row) for row in self.u) / n, 6),
            "v_mean": round(sum(sum(row) for row in self.v) / n, 6),
            "v_max": round(max(max(row) for row in self.v), 6),
        }
