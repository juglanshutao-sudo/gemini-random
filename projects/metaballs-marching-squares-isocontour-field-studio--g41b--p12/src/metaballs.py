import math
import numpy as np


def eval_field(balls, xs, ys):
    """Evaluate sum_i r_i^2 / ((x - cx_i)^2 + (y - cy_i)^2 + eps)."""
    X, Y = np.meshgrid(xs, ys)
    F = np.zeros_like(X, dtype=np.float64)
    for cx, cy, r in balls:
        if r <= 0.0 or not math.isfinite(r):
            raise ValueError("ball radius must be positive finite")
        F += (r * r) / ((X - cx) ** 2 + (Y - cy) ** 2 + 1e-9)
    return F


def marching_squares_segments(F, xs, ys, iso=1.0):
    if not math.isfinite(iso):
        raise ValueError("iso must be finite")
    h, w = F.shape
    segs = []

    def interp(v1, v2, p1, p2):
        t = (iso - v1) / (v2 - v1) if abs(v2 - v1) > 1e-12 else 0.5
        return (p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1]))

    for j in range(h - 1):
        for i in range(w - 1):
            v00, v10, v11, v01 = F[j, i], F[j, i + 1], F[j + 1, i + 1], F[j + 1, i]
            p00, p10, p11, p01 = (xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])
            pts = []
            if (v00 >= iso) != (v10 >= iso): pts.append(interp(v00, v10, p00, p10))
            if (v10 >= iso) != (v11 >= iso): pts.append(interp(v10, v11, p10, p11))
            if (v11 >= iso) != (v01 >= iso): pts.append(interp(v11, v01, p11, p01))
            if (v01 >= iso) != (v00 >= iso): pts.append(interp(v01, v00, p01, p00))
            if len(pts) == 2:
                segs.append((pts[0], pts[1]))
            elif len(pts) == 4:
                segs.append((pts[0], pts[1]))
                segs.append((pts[2], pts[3]))
    return segs
