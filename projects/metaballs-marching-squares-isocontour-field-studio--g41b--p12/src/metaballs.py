import numpy as np


def evaluate_field(xs: np.ndarray, ys: np.ndarray, balls: list[tuple[float, float, float]]) -> np.ndarray:
    """Evaluate sum_i r_i^2 / ((x - x_i)^2 + (y - y_i)^2 + eps)."""
    X, Y = np.meshgrid(xs, ys)
    F = np.zeros_like(X, dtype=np.float64)
    for bx, by, r in balls:
        if r <= 0:
            raise ValueError("Metaball radius must be > 0")
        F += (r * r) / ((X - bx) ** 2 + (Y - by) ** 2 + 1e-6)
    return F


def marching_squares(F: np.ndarray, xs: np.ndarray, ys: np.ndarray, iso: float = 1.0) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Extract linear-interpolated isocontour segments with bilinear saddle-point disambiguation (cases 5 & 10)."""
    F = np.asarray(F, dtype=np.float64)
    xs = np.asarray(xs, dtype=np.float64)
    ys = np.asarray(ys, dtype=np.float64)
    if F.ndim != 2 or len(xs) < 2 or len(ys) < 2 or F.shape != (len(ys), len(xs)):
        raise ValueError("F must be 2D with shape (len(ys), len(xs)) and both axes >= 2")
    if iso <= 0:
        raise ValueError("iso must be > 0")

    def interp(p1, p2, v1, v2):
        t = (iso - v1) / (v2 - v1) if abs(v2 - v1) > 1e-12 else 0.5
        t = max(0.0, min(1.0, float(t)))
        return (p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1]))

    segs = []
    ny, nx = F.shape
    for j in range(ny - 1):
        y0, y1 = float(ys[j]), float(ys[j + 1])
        for i in range(nx - 1):
            x0, x1 = float(xs[i]), float(xs[i + 1])
            v00, v10, v11, v01 = float(F[j, i]), float(F[j, i + 1]), float(F[j + 1, i + 1]), float(F[j + 1, i])
            mask = (1 if v00 >= iso else 0) | (2 if v10 >= iso else 0) | (4 if v11 >= iso else 0) | (8 if v01 >= iso else 0)
            if mask == 0 or mask == 15:
                continue
            # Edge indices: 0=bottom(00-10), 1=right(10-11), 2=top(11-01), 3=left(01-00)
            e = {}
            if (v00 >= iso) != (v10 >= iso):
                e[0] = interp((x0, y0), (x1, y0), v00, v10)
            if (v10 >= iso) != (v11 >= iso):
                e[1] = interp((x1, y0), (x1, y1), v10, v11)
            if (v11 >= iso) != (v01 >= iso):
                e[2] = interp((x1, y1), (x0, y1), v11, v01)
            if (v01 >= iso) != (v00 >= iso):
                e[3] = interp((x0, y1), (x0, y0), v01, v00)
            if mask in (5, 10) and len(e) == 4:
                center = 0.25 * (v00 + v10 + v11 + v01)
                # Separate vs connect diagonally opposite high corners based on center value
                if (mask == 5 and center >= iso) or (mask == 10 and center < iso):
                    segs.append((e[0], e[1]))
                    segs.append((e[2], e[3]))
                else:
                    segs.append((e[0], e[3]))
                    segs.append((e[1], e[2]))
            else:
                pts = list(e.values())
                if len(pts) == 2:
                    segs.append((pts[0], pts[1]))
    return segs
