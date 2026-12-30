import math

def _tricube(u):
    a = abs(u)
    if a >= 1.0:
        return 0.0
    t = 1.0 - a * a * a
    return t * t * t

def nadaraya_watson(xs, ys, xq, bandwidth):
    if len(xs) != len(ys) or not xs or bandwidth <= 0:
        raise ValueError("Invalid inputs")
    out = []
    for x0 in xq:
        num = den = 0.0
        for x, y in zip(xs, ys):
            w = math.exp(-0.5 * ((x - x0) / bandwidth) ** 2)
            num += w * y
            den += w
        out.append(num / den if den > 1e-15 else 0.0)
    return out

def loess_smooth(xs, ys, frac=0.35, iters=2):
    n = len(xs)
    if n != len(ys) or n < 3 or not (0 < frac <= 1.0):
        raise ValueError("Invalid LOESS inputs")
    for x, y in zip(xs, ys):
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError("Non-finite input")
    k = max(2, min(n, int(math.ceil(frac * n))))
    robust_w = [1.0] * n
    y_hat = [0.0] * n
    for it in range(iters + 1):
        for i in range(n):
            x0 = xs[i]
            dists = sorted((abs(xs[j] - x0), j) for j in range(n))
            h = dists[k - 1][0]
            if h < 1e-12:
                h = 1e-12
            sw = swx = swy = swxx = swxy = 0.0
            for d, j in dists[:k]:
                w = _tricube(d / h) * robust_w[j]
                dx = xs[j] - x0
                sw += w
                swx += w * dx
                swy += w * ys[j]
                swxx += w * dx * dx
                swxy += w * dx * ys[j]
            det = sw * swxx - swx * swx
            if abs(det) < 1e-15:
                y_hat[i] = swy / sw if sw > 1e-15 else ys[i]
            else:
                y_hat[i] = (swxx * swy - swx * swxy) / det
        if it < iters:
            res = [abs(ys[i] - y_hat[i]) for i in range(n)]
            s = sorted(res)[n // 2]
            if s < 1e-12:
                break
            for i in range(n):
                u = res[i] / (6.0 * s)
                robust_w[i] = (1.0 - u * u) ** 2 if u < 1.0 else 0.0
    return y_hat
