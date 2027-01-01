"""2D Edge Detection: Roberts Cross, Sobel 3x3, Scharr 3x3, and Full Canny Pipeline (Gaussian + NMS + Hysteresis)."""
import math


def _validate_img(img: list[list[float]]) -> tuple[int, int]:
    h = len(img)
    if h < 3 or len(img[0]) < 3:
        raise ValueError("Image must be at least 3x3")
    w = len(img[0])
    for row in img:
        if len(row) != w:
            raise ValueError("Ragged image rows")
        for v in row:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                raise ValueError("Image pixels must be finite real numbers")
    return h, w


def _validate_thresh(thresh: float) -> None:
    if isinstance(thresh, bool) or not isinstance(thresh, (int, float)) or not math.isfinite(thresh) or thresh <= 0.0:
        raise ValueError("Threshold must be a strictly positive finite float")


def edges_roberts(img: list[list[float]], thresh: float = 0.22) -> list[list[int]]:
    h, w = _validate_img(img)
    _validate_thresh(thresh)
    out = [[0] * w for _ in range(h)]
    t2 = thresh * thresh
    for r in range(h - 1):
        row0, row1 = img[r], img[r + 1]
        orow = out[r]
        for c in range(w - 1):
            gx = row0[c] - row1[c + 1]
            gy = row0[c + 1] - row1[c]
            if gx * gx + gy * gy >= t2:
                orow[c] = 1
    return out


def _grad_3x3(img: list[list[float]], k1: float, k2: float) -> tuple[list[list[float]], list[list[float]]]:
    h, w = len(img), len(img[0])
    norm = 2.0 * k1 + k2
    gx_m = [[0.0] * w for _ in range(h)]
    gy_m = [[0.0] * w for _ in range(h)]
    for r in range(1, h - 1):
        rm1, r0, rp1 = img[r - 1], img[r], img[r + 1]
        gxr, gyr = gx_m[r], gy_m[r]
        for c in range(1, w - 1):
            gx = (k1 * rm1[c + 1] + k2 * r0[c + 1] + k1 * rp1[c + 1] - k1 * rm1[c - 1] - k2 * r0[c - 1] - k1 * rp1[c - 1]) / norm
            gy = (k1 * rp1[c - 1] + k2 * rp1[c] + k1 * rp1[c + 1] - k1 * rm1[c - 1] - k2 * rm1[c] - k1 * rm1[c + 1]) / norm
            gxr[c] = gx
            gyr[c] = gy
    return gx_m, gy_m


def edges_sobel(img: list[list[float]], thresh: float = 0.25) -> list[list[int]]:
    h, w = _validate_img(img)
    _validate_thresh(thresh)
    gx_m, gy_m = _grad_3x3(img, 1.0, 2.0)
    t2 = thresh * thresh
    return [[1 if gx_m[r][c] ** 2 + gy_m[r][c] ** 2 >= t2 else 0 for c in range(w)] for r in range(h)]


def edges_scharr(img: list[list[float]], thresh: float = 0.25) -> list[list[int]]:
    h, w = _validate_img(img)
    _validate_thresh(thresh)
    gx_m, gy_m = _grad_3x3(img, 3.0, 10.0)
    t2 = thresh * thresh
    return [[1 if gx_m[r][c] ** 2 + gy_m[r][c] ** 2 >= t2 else 0 for c in range(w)] for r in range(h)]


def _gaussian_3x3(img: list[list[float]]) -> list[list[float]]:
    h, w = len(img), len(img[0])
    out = [row[:] for row in img]
    for r in range(1, h - 1):
        rm1, r0, rp1 = img[r - 1], img[r], img[r + 1]
        orow = out[r]
        for c in range(1, w - 1):
            orow[c] = (
                rm1[c - 1] + 2 * rm1[c] + rm1[c + 1]
                + 2 * r0[c - 1] + 4 * r0[c] + 2 * r0[c + 1]
                + rp1[c - 1] + 2 * rp1[c] + rp1[c + 1]
            ) * 0.0625
    return out


def edges_canny(img: list[list[float]], low: float = 0.10, high: float = 0.24) -> list[list[int]]:
    h, w = _validate_img(img)
    _validate_thresh(low)
    _validate_thresh(high)
    if low > high:
        raise ValueError("Canny requires low <= high")
    smooth = _gaussian_3x3(img)
    gx_m, gy_m = _grad_3x3(smooth, 1.0, 2.0)
    mag = [[math.hypot(gx_m[r][c], gy_m[r][c]) for c in range(w)] for r in range(h)]
    nms = [[0.0] * w for _ in range(h)]
    for r in range(1, h - 1):
        for c in range(1, w - 1):
            m = mag[r][c]
            if m < low:
                continue
            ang = math.degrees(math.atan2(gy_m[r][c], gx_m[r][c])) % 180.0
            if ang < 22.5 or ang >= 157.5:
                n1, n2 = mag[r][c - 1], mag[r][c + 1]
            elif ang < 67.5:
                # Image coords (r down, c right): gx>0, gy>0 points along (+1,+1)/(-1,-1)
                n1, n2 = mag[r - 1][c - 1], mag[r + 1][c + 1]
            elif ang < 112.5:
                n1, n2 = mag[r - 1][c], mag[r + 1][c]
            else:
                n1, n2 = mag[r - 1][c + 1], mag[r + 1][c - 1]
            if m >= n1 and m >= n2:
                nms[r][c] = m
    out = [[0] * w for _ in range(h)]
    stack = []
    for r in range(1, h - 1):
        for c in range(1, w - 1):
            if nms[r][c] >= high:
                out[r][c] = 1
                stack.append((r, c))
    while stack:
        r, c = stack.pop()
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                nr, nc = r + dr, c + dc
                if 1 <= nr < h - 1 and 1 <= nc < w - 1 and out[nr][nc] == 0 and nms[nr][nc] >= low:
                    out[nr][nc] = 1
                    stack.append((nr, nc))
    return out


def edge_f1(pred: list[list[int]], gt: list[list[int]], tol_px: int = 1) -> float:
    if len(pred) != len(gt) or not pred or any(len(rp) != len(rg) for rp, rg in zip(pred, gt)):
        raise ValueError("pred and gt must have identical non-empty 2D shapes")
    h, w = len(gt), len(gt[0])
    tp = fp = fn = 0
    for r in range(h):
        for c in range(w):
            if pred[r][c]:
                matched = False
                for dr in range(-tol_px, tol_px + 1):
                    for dc in range(-tol_px, tol_px + 1):
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < h and 0 <= nc < w and gt[nr][nc]:
                            matched = True
                            break
                    if matched:
                        break
                if matched:
                    tp += 1
                else:
                    fp += 1
            if gt[r][c]:
                matched = False
                for dr in range(-tol_px, tol_px + 1):
                    for dc in range(-tol_px, tol_px + 1):
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < h and 0 <= nc < w and pred[nr][nc]:
                            matched = True
                            break
                    if matched:
                        break
                if not matched:
                    fn += 1
    denom = 2 * tp + fp + fn
    return (2.0 * tp / denom) if denom > 0 else 1.0
