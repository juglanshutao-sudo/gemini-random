import math, random

class ElasticGas2D:
    def __init__(self, n=60, width=10.0, height=10.0, radius=0.18, speed=2.0, seed=42):
        if n < 2 or width <= 0 or height <= 0 or radius <= 0 or speed < 0:
            raise ValueError("Invalid simulation parameters")
        self.width = float(width)
        self.height = float(height)
        self.radius = float(radius)
        rng = random.Random(seed)
        self.particles = []
        cols = max(2, int(math.ceil(math.sqrt(n))))
        dx = width / (cols + 1)
        dy = height / (math.ceil(n / cols) + 1)
        for i in range(n):
            cx = (i % cols + 1) * dx
            cy = (i // cols + 1) * dy
            ang = rng.uniform(0, 2 * math.pi)
            self.particles.append([cx, cy, speed * math.cos(ang), speed * math.sin(ang)])

    def kinetic_energy(self):
        return 0.5 * sum(p[2] * p[2] + p[3] * p[3] for p in self.particles)

    def speed_histogram(self, bins=12):
        speeds = [math.hypot(p[2], p[3]) for p in self.particles]
        vmax = max(speeds) if speeds else 1.0
        vmax = max(vmax, 1e-6)
        counts = [0] * bins
        for s in speeds:
            b = min(bins - 1, int(s / vmax * bins))
            counts[b] += 1
        return counts, vmax

    def step(self, dt=0.01):
        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("dt must be positive finite")
        r = self.radius
        w, h = self.width, self.height
        ps = self.particles
        for p in ps:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            if p[0] < r:
                p[0] = r; p[2] = abs(p[2])
            elif p[0] > w - r:
                p[0] = w - r; p[2] = -abs(p[2])
            if p[1] < r:
                p[1] = r; p[3] = abs(p[3])
            elif p[1] > h - r:
                p[1] = h - r; p[3] = -abs(p[3])
        # Elastic equal-mass disk collisions
        n = len(ps)
        min_d = 2.0 * r
        min_d2 = min_d * min_d
        for i in range(n):
            pi = ps[i]
            for j in range(i + 1, n):
                pj = ps[j]
                dx = pj[0] - pi[0]
                dy = pj[1] - pi[1]
                d2 = dx * dx + dy * dy
                if 1e-12 < d2 < min_d2:
                    d = math.sqrt(d2)
                    nx, ny = dx / d, dy / d
                    rvx, rvy = pj[2] - pi[2], pj[3] - pi[3]
                    vn = rvx * nx + rvy * ny
                    if vn < 0:
                        pi[2] += vn * nx; pi[3] += vn * ny
                        pj[2] -= vn * nx; pj[3] -= vn * ny
                    overlap = 0.5 * (min_d - d)
                    pi[0] -= overlap * nx; pi[1] -= overlap * ny
                    pj[0] += overlap * nx; pj[1] += overlap * ny
