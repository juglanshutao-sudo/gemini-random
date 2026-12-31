"""2D Line Detection: Standard Hough, Progressive Randomized Hough, PCA-Gradient Hough, Sequential RANSAC (V2)."""
from __future__ import annotations
import math
import numpy as np


def canonicalize_line(theta: float, rho: float) -> tuple[float, float]:
    """Canonicalize (theta, rho) so theta in [0, pi) with consistent normal orientation."""
    th = float(theta) % (2.0 * math.pi)
    rh = float(rho)
    if th >= math.pi:
        th -= math.pi
        rh = -rh
    # Guard floating-point wrap right at pi -> 0
    if abs(th - math.pi) < 1e-12:
        th = 0.0
        rh = -rh
    return th, rh


def make_line_scene(
    n_lines: int = 5,
    pts_per_line: int = 40,
    noise_sigma: float = 0.02,
    outlier_ratio: float = 0.3,
    seed: int = 0,
) -> tuple[np.ndarray, list[tuple[float, float]]]:
    if isinstance(n_lines, bool) or not isinstance(n_lines, int) or n_lines < 1:
        raise ValueError("n_lines must be int >= 1")
    if not (0.0 <= outlier_ratio < 1.0):
        raise ValueError("outlier_ratio must be in [0, 1)")
    if noise_sigma < 0.0 or not math.isfinite(noise_sigma):
        raise ValueError("noise_sigma must be finite >= 0")
    rng = np.random.default_rng(int(seed))
    gt_lines: list[tuple[float, float]] = []
    pts_list = []
    for k in range(n_lines):
        th = float((k + 0.5) * math.pi / n_lines + rng.uniform(-0.08, 0.08))
        rh = float(rng.uniform(-0.65, 0.65))
        th, rh = canonicalize_line(th, rh)
        gt_lines.append((th, rh))
        ct, st = math.cos(th), math.sin(th)
        ts = rng.uniform(-0.85, 0.85, size=pts_per_line)
        xs = rh * ct - ts * st + rng.normal(0.0, noise_sigma, size=pts_per_line)
        ys = rh * st + ts * ct + rng.normal(0.0, noise_sigma, size=pts_per_line)
        pts_list.append(np.column_stack([xs, ys]))
    inliers = np.vstack(pts_list)
    n_out = int(round(len(inliers) * outlier_ratio / max(1e-9, 1.0 - outlier_ratio)))
    if n_out > 0:
        outliers = rng.uniform(-1.1, 1.1, size=(n_out, 2))
        pts = np.vstack([inliers, outliers])
    else:
        pts = inliers
    return pts, gt_lines


def _extract_peaks_periodic(
    acc: np.ndarray,
    thetas: np.ndarray,
    rhos: np.ndarray,
    top_k: int = 5,
    nms_t: int = 5,
    nms_r: int = 5,
) -> list[tuple[float, float]]:
    """Greedy peak extraction with periodic wrap across theta=0/pi (reflecting rho -> -rho)."""
    work = acc.copy()
    nt, nr = work.shape
    peaks: list[tuple[float, float]] = []
    for _ in range(top_k):
        idx = int(np.argmax(work))
        if work.flat[idx] <= 0:
            break
        ti, ri = divmod(idx, nr)
        peaks.append(canonicalize_line(float(thetas[ti]), float(rhos[ri])))
        for dt in range(-nms_t, nms_t + 1):
            t2 = ti + dt
            if 0 <= t2 < nt:
                r_center = ri
            else:
                # Wrap across theta=0/pi boundary: rho flips sign -> index nr - 1 - ri
                t2 = t2 % nt
                r_center = (nr - 1) - ri
            r0 = max(0, r_center - nms_r)
            r1 = min(nr, r_center + nms_r + 1)
            work[t2, r0:r1] = 0.0
    return peaks


def standard_hough(
    pts: np.ndarray,
    n_theta: int = 90,
    n_rho: int = 90,
    rho_max: float = 1.6,
    top_k: int = 5,
) -> list[tuple[float, float]]:
    if rho_max <= 0.0 or n_rho < 2 or n_theta < 2:
        raise ValueError("invalid Hough grid parameters")
    thetas = np.linspace(0.0, math.pi, n_theta, endpoint=False)
    rhos = np.linspace(-rho_max, rho_max, n_rho)
    cos_t, sin_t = np.cos(thetas), np.sin(thetas)
    # Vectorized voting
    r_vals = pts[:, 0:1] * cos_t[None, :] + pts[:, 1:2] * sin_t[None, :]
    r_idx = np.rint((r_vals + rho_max) * (n_rho - 1) / (2.0 * rho_max)).astype(int)
    valid = (r_idx >= 0) & (r_idx < n_rho)
    acc = np.zeros((n_theta, n_rho), dtype=np.float64)
    for ti in range(n_theta):
        v = valid[:, ti]
        if np.any(v):
            np.add.at(acc[ti], r_idx[v, ti], 1.0)
    return _extract_peaks_periodic(acc, thetas, rhos, top_k=top_k)


def progressive_probabilistic_hough(
    pts: np.ndarray,
    n_theta: int = 90,
    n_rho: int = 90,
    rho_max: float = 1.6,
    top_k: int = 5,
    pair_samples: int = 1200,
    inlier_thresh: float = 0.045,
    seed: int = 0,
) -> list[tuple[float, float]]:
    """Randomized Pair-Voting Hough (RHT-style): sample point pairs, vote their exact line, peel inliers."""
    if rho_max <= 0.0 or n_rho < 2 or n_theta < 2:
        raise ValueError("invalid Hough grid parameters")
    rng = np.random.default_rng(int(seed))
    remaining = pts.copy()
    detected: list[tuple[float, float]] = []
    thetas = np.linspace(0.0, math.pi, n_theta, endpoint=False)
    rhos = np.linspace(-rho_max, rho_max, n_rho)
    for _ in range(top_k):
        m = len(remaining)
        if m < 6:
            break
        n_pairs = min(pair_samples, m * (m - 1) // 2)
        i1 = rng.integers(0, m, size=n_pairs)
        i2 = (i1 + rng.integers(1, m, size=n_pairs)) % m
        diff = remaining[i2] - remaining[i1]
        dnorm = np.hypot(diff[:, 0], diff[:, 1])
        ok = dnorm > 0.08
        if not np.any(ok):
            break
        nx = -diff[ok, 1] / dnorm[ok]
        ny = diff[ok, 0] / dnorm[ok]
        th = np.arctan2(ny, nx) % (2.0 * math.pi)
        rh = remaining[i1[ok], 0] * nx + remaining[i1[ok], 1] * ny
        flip = th >= math.pi
        th = np.where(flip, th - math.pi, th)
        rh = np.where(flip, -rh, rh)
        ti = np.clip((th / math.pi * n_theta).astype(int), 0, n_theta - 1)
        ri = np.rint((rh + rho_max) * (n_rho - 1) / (2.0 * rho_max)).astype(int)
        v = (ri >= 0) & (ri < n_rho)
        if not np.any(v):
            break
        acc = np.zeros((n_theta, n_rho), dtype=np.float64)
        np.add.at(acc, (ti[v], ri[v]), 1.0)
        best = _extract_peaks_periodic(acc, thetas, rhos, top_k=1)
        if not best:
            break
        bth, brh = best[0]
        # Refine on inliers & peel
        dist = np.abs(remaining[:, 0] * math.cos(bth) + remaining[:, 1] * math.sin(bth) - brh)
        inl = dist < inlier_thresh
        if int(np.sum(inl)) >= 4:
            sub = remaining[inl]
            mu = sub.mean(axis=0)
            _, _, vt = np.linalg.svd(sub - mu, full_matrices=False)
            nvec = np.array([-vt[0, 1], vt[0, 0]])
            th_r, rh_r = canonicalize_line(math.atan2(nvec[1], nvec[0]), float(np.dot(mu, nvec)))
            detected.append((th_r, rh_r))
            remaining = remaining[~inl]
        else:
            detected.append((bth, brh))
            break
    return detected


def estimate_local_normals_pca(pts: np.ndarray, k: int = 8) -> np.ndarray:
    """Estimate noisy point normals via local k-NN PCA (no oracle ground truth)."""
    n = len(pts)
    k_eff = min(max(3, k), n)
    d2 = np.sum((pts[:, None, :] - pts[None, :, :]) ** 2, axis=2)
    nbrs = np.argpartition(d2, k_eff - 1, axis=1)[:, :k_eff]
    normals = np.zeros(n, dtype=np.float64)
    for i in range(n):
        sub = pts[nbrs[i]]
        c = sub - sub.mean(axis=0)
        cov = c.T @ c
        evals, evecs = np.linalg.eigh(cov)
        # Smallest eigenvector is local normal
        nv = evecs[:, 0]
        normals[i] = math.atan2(nv[1], nv[0]) % math.pi
    return normals


def gradient_hough(
    pts: np.ndarray,
    n_theta: int = 90,
    n_rho: int = 90,
    rho_max: float = 1.6,
    top_k: int = 5,
    angle_window: int = 3,
) -> list[tuple[float, float]]:
    """Gradient-guided Hough using local k-NN PCA normals estimated solely from noisy edge points."""
    if rho_max <= 0.0 or n_rho < 2 or n_theta < 2:
        raise ValueError("invalid Hough grid parameters")
    est_normals = estimate_local_normals_pca(pts, k=8)
    thetas = np.linspace(0.0, math.pi, n_theta, endpoint=False)
    rhos = np.linspace(-rho_max, rho_max, n_rho)
    acc = np.zeros((n_theta, n_rho), dtype=np.float64)
    base_ti = np.rint(est_normals / math.pi * n_theta).astype(int) % n_theta
    for dt in range(-angle_window, angle_window + 1):
        ti = (base_ti + dt) % n_theta
        ct = np.cos(thetas[ti])
        st = np.sin(thetas[ti])
        r_val = pts[:, 0] * ct + pts[:, 1] * st
        ri = np.rint((r_val + rho_max) * (n_rho - 1) / (2.0 * rho_max)).astype(int)
        v = (ri >= 0) & (ri < n_rho)
        np.add.at(acc, (ti[v], ri[v]), 1.0)
    return _extract_peaks_periodic(acc, thetas, rhos, top_k=top_k)


def sequential_ransac(
    pts: np.ndarray,
    top_k: int = 5,
    n_iter: int = 180,
    inlier_thresh: float = 0.045,
    seed: int = 0,
) -> list[tuple[float, float]]:
    """Sequential RANSAC with SVD refit and sign-safe canonicalization (fixes R2 P0 wrap bug)."""
    rng = np.random.default_rng(int(seed))
    remaining = pts.copy()
    lines: list[tuple[float, float]] = []
    for _ in range(top_k):
        m = len(remaining)
        if m < 4:
            break
        best_inliers = None
        best_cnt = 0
        for _ in range(n_iter):
            i, j = rng.choice(m, size=2, replace=False)
            d = remaining[j] - remaining[i]
            dn = float(np.hypot(d[0], d[1]))
            if dn < 1e-6:
                continue
            nvec = np.array([-d[1] / dn, d[0] / dn])
            rh = float(np.dot(remaining[i], nvec))
            dist = np.abs(remaining @ nvec - rh)
            inl = dist < inlier_thresh
            cnt = int(np.sum(inl))
            if cnt > best_cnt:
                best_cnt = cnt
                best_inliers = inl
        if best_inliers is None or best_cnt < 4:
            break
        sub = remaining[best_inliers]
        mu = sub.mean(axis=0)
        _, _, vt = np.linalg.svd(sub - mu, full_matrices=False)
        nvec = np.array([-vt[0, 1], vt[0, 0]])
        th = math.atan2(nvec[1], nvec[0])
        rh = float(np.dot(mu, nvec))
        th, rh = canonicalize_line(th, rh)
        # Re-verify projection with canonical normal vector so rho sign is exact at theta=0
        cvec = np.array([math.cos(th), math.sin(th)])
        rh = float(np.dot(mu, cvec))
        lines.append((th, rh))
        remaining = remaining[~best_inliers]
    return lines


def evaluate_lines(
    gt: list[tuple[float, float]],
    pred: list[tuple[float, float]],
    th_tol: float = 0.08,
    rho_tol: float = 0.07,
) -> tuple[float, float]:
    """Return (F1 score, mean angular error in rad of matched lines)."""
    if not pred:
        return 0.0, float("nan")
    used = set()
    errs = []
    tp = 0
    for gth, grh in gt:
        best_j, best_e = None, 1e9
        for j, (pth, prh) in enumerate(pred):
            if j in used:
                continue
            # Account for periodic wrap across theta=0/pi with rho -> -rho
            d1_th = abs(gth - pth)
            d1_rh = abs(grh - prh)
            d2_th = math.pi - d1_th
            d2_rh = abs(grh + prh)
            if d1_th <= d2_th:
                dth, drh = d1_th, d1_rh
            else:
                dth, drh = d2_th, d2_rh
            if dth <= th_tol and drh <= rho_tol and dth < best_e:
                best_e = dth
                best_j = j
        if best_j is not None:
            used.add(best_j)
            tp += 1
            errs.append(best_e)
    prec = tp / float(len(pred))
    rec = tp / float(len(gt))
    f1 = 2.0 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
    return f1, (float(np.mean(errs)) if errs else float("nan"))
