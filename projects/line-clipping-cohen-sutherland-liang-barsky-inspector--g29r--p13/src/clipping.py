import math

INSIDE, LEFT, RIGHT, BOTTOM, TOP = 0, 1, 2, 4, 8


def _check_num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError("Coordinates must be finite numbers, not bool")
    return float(v)


def _check_rect(rect):
    xmin, ymin, xmax, ymax = (_check_num(v) for v in rect)
    if xmin >= xmax or ymin >= ymax:
        raise ValueError("Invalid clip rectangle")
    return xmin, ymin, xmax, ymax


def outcode(x, y, rect):
    xmin, ymin, xmax, ymax = rect
    code = INSIDE
    if x < xmin: code |= LEFT
    elif x > xmax: code |= RIGHT
    if y < ymin: code |= BOTTOM
    elif y > ymax: code |= TOP
    return code


def cohen_sutherland(p0, p1, rect):
    xmin, ymin, xmax, ymax = _check_rect(rect)
    x0, y0 = _check_num(p0[0]), _check_num(p0[1])
    x1, y1 = _check_num(p1[0]), _check_num(p1[1])
    c0, c1 = outcode(x0, y0, (xmin, ymin, xmax, ymax)), outcode(x1, y1, (xmin, ymin, xmax, ymax))
    for _ in range(16):
        if (c0 | c1) == 0:
            return (x0, y0), (x1, y1)
        if (c0 & c1) != 0:
            return None
        c_out = c0 if c0 else c1
        if c_out & TOP:
            x = x0 + (x1 - x0) * (ymax - y0) / (y1 - y0)
            y = ymax
        elif c_out & BOTTOM:
            x = x0 + (x1 - x0) * (ymin - y0) / (y1 - y0)
            y = ymin
        elif c_out & RIGHT:
            y = y0 + (y1 - y0) * (xmax - x0) / (x1 - x0)
            x = xmax
        else:
            y = y0 + (y1 - y0) * (xmin - x0) / (x1 - x0)
            x = xmin
        if c_out == c0:
            x0, y0, c0 = x, y, outcode(x, y, (xmin, ymin, xmax, ymax))
        else:
            x1, y1, c1 = x, y, outcode(x, y, (xmin, ymin, xmax, ymax))
    return None


def liang_barsky(p0, p1, rect):
    xmin, ymin, xmax, ymax = _check_rect(rect)
    x0, y0 = _check_num(p0[0]), _check_num(p0[1])
    x1, y1 = _check_num(p1[0]), _check_num(p1[1])
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x0 - xmin), (dx, xmax - x0), (-dy, y0 - ymin), (dy, ymax - y0)):
        if p == 0.0:
            if q < 0.0:
                return None
        else:
            r = q / p
            if p < 0.0:
                if r > t1: return None
                if r > t0: t0 = r
            else:
                if r < t0: return None
                if r < t1: t1 = r
    return (x0 + t0 * dx, y0 + t0 * dy), (x0 + t1 * dx, y0 + t1 * dy)
