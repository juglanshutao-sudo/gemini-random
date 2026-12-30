import math

def _check_rect(xmin, ymin, xmax, ymax):
    for v in (xmin, ymin, xmax, ymax):
        if not math.isfinite(v):
            raise ValueError("Clip rect must be finite")
    if xmin >= xmax or ymin >= ymax:
        raise ValueError("Clip rect must satisfy xmin < xmax and ymin < ymax")

def cohen_sutherland(x0, y0, x1, y1, xmin, ymin, xmax, ymax):
    _check_rect(xmin, ymin, xmax, ymax)
    for v in (x0, y0, x1, y1):
        if not math.isfinite(v):
            raise ValueError("Segment coordinates must be finite")
    def code(x, y):
        c = 0
        if x < xmin: c |= 1
        elif x > xmax: c |= 2
        if y < ymin: c |= 4
        elif y > ymax: c |= 8
        return c
    c0, c1 = code(x0, y0), code(x1, y1)
    while True:
        if not (c0 | c1):
            return (float(x0), float(y0), float(x1), float(y1))
        if c0 & c1:
            return None
        cout = c0 or c1
        if cout & 8:
            x = x0 + (x1 - x0) * (ymax - y0) / (y1 - y0); y = ymax
        elif cout & 4:
            x = x0 + (x1 - x0) * (ymin - y0) / (y1 - y0); y = ymin
        elif cout & 2:
            y = y0 + (y1 - y0) * (xmax - x0) / (x1 - x0); x = xmax
        else:
            y = y0 + (y1 - y0) * (xmin - x0) / (x1 - x0); x = xmin
        if cout == c0:
            x0, y0 = x, y; c0 = code(x0, y0)
        else:
            x1, y1 = x, y; c1 = code(x1, y1)

def liang_barsky(x0, y0, x1, y1, xmin, ymin, xmax, ymax):
    _check_rect(xmin, ymin, xmax, ymax)
    for v in (x0, y0, x1, y1):
        if not math.isfinite(v):
            raise ValueError("Segment coordinates must be finite")
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x0 - xmin), (dx, xmax - x0), (-dy, y0 - ymin), (dy, ymax - y0)):
        if p == 0.0:
            if q < 0.0:
                return None
        else:
            t = q / p
            if p < 0.0:
                if t > t1: return None
                if t > t0: t0 = t
            else:
                if t < t0: return None
                if t < t1: t1 = t
    return (x0 + t0 * dx, y0 + t0 * dy, x0 + t1 * dx, y0 + t1 * dy)
