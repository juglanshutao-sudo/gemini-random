import math
import numpy as np


def _validate_pos_finite(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x <= 0.0:
        raise ValueError(f"{name} must be a positive finite number")


def _validate_finite(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError(f"{name} must be a finite number")


class BoidFlock:
    def __init__(self, n=60, width=400.0, height=400.0, max_speed=4.0, seed=0):
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ValueError("n must be an integer >= 1")
        _validate_pos_finite(width, "width")
        _validate_pos_finite(height, "height")
        _validate_pos_finite(max_speed, "max_speed")
        rng = np.random.default_rng(seed)
        self.width = float(width)
        self.height = float(height)
        self.max_speed = float(max_speed)
        self.pos = np.column_stack([rng.uniform(0.0, width, n), rng.uniform(0.0, height, n)])
        ang = rng.uniform(0.0, 2.0 * np.pi, n)
        self.vel = np.column_stack([np.cos(ang), np.sin(ang)]) * (max_speed * 0.6)

    def step(self, radius=45.0, sep_radius=18.0, w_sep=1.5, w_ali=1.0, w_coh=0.8, predator=None, w_pred=2.5):
        _validate_pos_finite(radius, "radius")
        _validate_pos_finite(sep_radius, "sep_radius")
        _validate_finite(w_sep, "w_sep")
        _validate_finite(w_ali, "w_ali")
        _validate_finite(w_coh, "w_coh")
        _validate_finite(w_pred, "w_pred")
        cell = max(radius, 1.0)
        nx = max(1, int(math.ceil(self.width / cell)))
        ny = max(1, int(math.ceil(self.height / cell)))
        grid = {}
        for i, (x, y) in enumerate(self.pos):
            key = (int(x // cell) % nx, int(y // cell) % ny)
            grid.setdefault(key, []).append(i)
        new_vel = self.vel.copy()
        r2, sr2 = radius * radius, sep_radius * sep_radius
        hw, hh = 0.5 * self.width, 0.5 * self.height
        for i in range(len(self.pos)):
            cx, cy = int(self.pos[i, 0] // cell) % nx, int(self.pos[i, 1] // cell) % ny
            sep = np.zeros(2); ali = np.zeros(2); coh = np.zeros(2); cnt = 0
            seen_cells = set()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    ck = ((cx + dx) % nx, (cy + dy) % ny)
                    if ck in seen_cells:
                        continue
                    seen_cells.add(ck)
                    for j in grid.get(ck, ()):
                        if i == j:
                            continue
                        diff = self.pos[j] - self.pos[i]
                        # Minimum-image toroidal wrap
                        if diff[0] > hw: diff[0] -= self.width
                        elif diff[0] < -hw: diff[0] += self.width
                        if diff[1] > hh: diff[1] -= self.height
                        elif diff[1] < -hh: diff[1] += self.height
                        d2 = float(diff[0] * diff[0] + diff[1] * diff[1])
                        if d2 < r2:
                            cnt += 1
                            ali += self.vel[j]
                            coh += diff
                            if d2 < sr2 and d2 > 1e-9:
                                sep -= diff / d2
            if cnt > 0:
                ali = ali / cnt - self.vel[i]
                coh = coh / cnt
                new_vel[i] += 0.05 * (w_sep * sep * 20.0 + w_ali * ali + w_coh * coh * 0.1)
            if predator is not None:
                pdiff = self.pos[i] - np.asarray(predator, dtype=np.float64)
                if pdiff[0] > hw: pdiff[0] -= self.width
                elif pdiff[0] < -hw: pdiff[0] += self.width
                if pdiff[1] > hh: pdiff[1] -= self.height
                elif pdiff[1] < -hh: pdiff[1] += self.height
                pd2 = float(pdiff[0] * pdiff[0] + pdiff[1] * pdiff[1])
                if 1e-9 < pd2 < (radius * 1.5) ** 2:
                    new_vel[i] += 0.1 * w_pred * pdiff / math.sqrt(pd2)
            spd = float(np.linalg.norm(new_vel[i]))
            if spd > self.max_speed:
                new_vel[i] *= self.max_speed / spd
        self.vel = new_vel
        self.pos = (self.pos + self.vel) % np.array([self.width, self.height])
