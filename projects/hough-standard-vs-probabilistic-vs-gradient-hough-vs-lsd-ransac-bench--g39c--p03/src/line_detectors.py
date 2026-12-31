import numpy as np


def generate_line_scene(n_lines: int = 4, pts_per_line: int = 80, outlier_ratio: float = 0.3,
                        noise_std: float = 0.8, size: float = 100.0, seed: int = 0):
    """Generate 2D edge points with normal orientations along K ground-truth lines plus uniform outliers."""
    rng = np.random.default_rng(seed)
    gt_lines = []
    pts = []
    normals = []
    # Well-separated angles and offsets
    base_thetas = np.linspace(0.15, np.pi - 0.15, n_lines, endpoint=False)
    for i in range(n_lines):
        th = float(base_thetas[i] + rng.uniform(-0.08, 0.08))
        rho = float(rng.uniform(-0.32 * size, 0.32 * size))
        gt_lines.append((rho, th))
        # Points along line: x cos th + y sin th = rho
        t = rng.uniform(-0.45 * size, 0.45 * size, size=pts_per_line)
        x = rho * np.cos(th) - t * np.sin(th) + rng.normal(0.0, noise_std, size=pts_per_line)
        y = rho * np.sin(th) + t * np.cos(th) + rng.normal(0.0, noise_std, size=pts_per_line)
        pts.append(np.column_stack([x, y]))
        # Noisy edge normal orientation
        n_th = th + rng.normal(0.0, 0.06, size=pts_per_line)
        normals.append(n_th)
    inliers = np.vstack(pts)
    inlier_norms = np.concatenate(normals)
    n_out = int(len(inliers) * outlier_ratio / max(1e-6, 1.0 - outlier_ratio))
    if n_out > 0:
        out_pts = rng.uniform(-0.5 * size, 0.5 * size, size=(n_out, 2))
        out_norms = rng.uniform(0.0, np.pi, size=n_out)
        all_pts = np.vstack([inliers, out_pts])
        all_norms = np.concatenate([inlier_norms, out_norms])
    else:
        all_pts, all_norms = inliers, inlier_norms
    perm = rng.permutation(len(all_pts))
    return all_pts[perm], all_norms[perm], gt_lines


def _extract_peaks(acc: np.ndarray, rhos: np.ndarray, thetas: np.ndarray, k: int,
                   nms_rho: int = 4, nms_th: int = 4) -> list[tuple[float, float]]:
    work = acc.copy()
    peaks = []
    nr, nt = work.shape
    for _ in range(k):
        idx = int(np.argmax(work))
        if work.flat[idx] <= 0:
            break
        ri, ti = divmod(idx, nt)
        peaks.append((float(rhos[ri]), float(thetas[ti])))
        r0, r1 = max(0, ri - nms_rho), min(nr, ri + nms_rho + 1)
        t0, t1 = max(0, ti - nms_th), min(nt, ti + nms_th + 1)
        work[r0:r1, t0:t1] = 0
    return peaks


def standard_hough(pts: np.ndarray, k: int, n_theta: int = 180, n_rho: int = 160, rho_max: float = 80.0):
    thetas = np.linspace(0.0, np.pi, n_theta, endpoint=False)
    rhos = np.linspace(-rho_max, rho_max, n_rho)
    cos_t, sin_t = np.cos(thetas), np.sin(thetas)
    # Vectorized voting: (N, n_theta)
    r_vals = pts[:, 0:1] * cos_t[None, :] + pts[:, 1:2] * sin_t[None, :]
    r_idx = np.rint((r_vals + rho_max) * ((n_rho - 1) / (2.0 * rho_max))).astype(np.int64)
    acc = np.zeros((n_rho, n_theta), dtype=np.int32)
    valid = (r_idx >= 0) & (r_idx < n_rho)
    cols = np.broadcast_to(np.arange(n_theta)[None, :], r_idx.shape)
    np.add.at(acc, (r_idx[valid], cols[valid]), 1)
    return _extract_peaks(acc, rhos, thetas, k)


def probabilistic_hough(pts: np.ndarray, k: int, sample_frac: float = 0.35, n_theta: int = 180,
                        n_rho: int = 160, rho_max: float = 80.0, seed: int = 0):
    rng = np.random.default_rng(seed)
    m = max(k * 6, int(len(pts) * sample_frac))
    idx = rng.choice(len(pts), size=min(m, len(pts)), replace=False)
    return standard_hough(pts[idx], k, n_theta=n_theta, n_rho=n_rho, rho_max=rho_max)


def gradient_hough(pts: np.ndarray, normals: np.ndarray, k: int, n_theta: int = 180,
                   n_rho: int = 160, rho_max: float = 80.0, half_win: int = 3):
    """Gradient-guided Hough: each point votes only within +-half_win bins of its edge normal."""
    thetas = np.linspace(0.0, np.pi, n_theta, endpoint=False)
    rhos = np.linspace(-rho_max, rho_max, n_rho)
    acc = np.zeros((n_rho, n_theta), dtype=np.int32)
    t_center = np.rint((normals % np.pi) * (n_theta / np.pi)).astype(np.int64) % n_theta
    offsets = np.arange(-half_win, half_win + 1)
    t_idx = (t_center[:, None] + offsets[None, :]) % n_theta
    cos_t = np.cos(thetas[t_idx])
    sin_t = np.sin(thetas[t_idx])
    r_vals = pts[:, 0:1] * cos_t + pts[:, 1:2] * sin_t
    r_idx = np.rint((r_vals + rho_max) * ((n_rho - 1) / (2.0 * rho_max))).astype(np.int64)
    valid = (r_idx >= 0) & (r_idx < n_rho)
    np.add.at(acc, (r_idx[valid], t_idx[valid]), 1)
    return _extract_peaks(acc, rhos, thetas, k)


def sequential_ransac(pts: np.ndarray, k: int, inlier_thresh: float = 2.2,
                      n_trials: int = 180, seed: int = 0):
    """Sequential Multi-Line RANSAC with least-squares TLS refitting."""
    rng = np.random.default_rng(seed)
    rem = pts.copy()
    found = []
    for _ in range(k):
        n = len(rem)
        if n < 6:
            break
        i1 = rng.integers(0, n, size=n_trials)
        i2 = rng.integers(0, n, size=n_trials)
        diff = rem[i2] - rem[i1]
        norm = np.hypot(diff[:, 0], diff[:, 1])
        ok = norm > 1e-6
        if not np.any(ok):
            break
        # Normal vector (-dy, dx) / norm
        nx = -diff[ok, 1] / norm[ok]
        ny = diff[ok, 0] / norm[ok]
        # Canonicalize angle to [0, pi)
        flip = ny < 0
        nx = np.where(flip, -nx, nx)
        ny = np.where(flip, -ny, ny)
        rho = rem[i1[ok], 0] * nx + rem[i1[ok], 1] * ny
        # Count inliers for all trials via matrix multiply
        dists = np.abs(rem @ np.vstack([nx, ny]) - rho[None, :])
        counts = np.sum(dists <= inlier_thresh, axis=0)
        best = int(np.argmax(counts))
        if counts[best] < 5:
            break
        inlier_mask = dists[:, best] <= inlier_thresh
        inliers = rem[inlier_mask]
        # PCA / TLS refit on inliers
        mu = np.mean(inliers, axis=0)
        centered = inliers - mu
        _, _, vt = np.linalg.svd(centered, full_matrices=False)
        nvec = vt[-1]
        if nvec[1] < 0 or (nvec[1] == 0 and nvec[0] < 0):
            nvec = -nvec
        th = float(np.arctan2(nvec[1], nvec[0]) % np.pi)
        rh = float(np.dot(mu, nvec))
        found.append((rh, th))
        rem = rem[~inlier_mask]
    return found


def match_lines_f1(gt: list[tuple[float, float]], est: list[tuple[float, float]],
                   rho_tol: float = 4.0, theta_tol_deg: float = 5.0) -> tuple[float, float]:
    """Greedy bipartite matching returning (F1, mean angular error in degrees)."""
    if not gt or not est:
        return 0.0, 90.0
    used = set()
    matched = 0
    ang_errs = []
    for gr, gt_th in gt:
        best_j, best_cost, best_ang = -1, 1e9, 90.0
        for j, (er, et) in enumerate(est):
            if j in used:
                continue
            dth = abs(gt_th - et)
            if dth > np.pi / 2.0:
                dth = np.pi - dth
                dr = abs(gr + er)
            else:
                dr = abs(gr - er)
            deg = float(np.rad2deg(dth))
            if dr <= rho_tol and deg <= theta_tol_deg:
                cost = dr + deg
                if cost < best_cost:
                    best_cost, best_j, best_ang = cost, j, deg
        if best_j >= 0:
            used.add(best_j)
            matched += 1
            ang_errs.append(best_ang)
    prec = matched / len(est)
    rec = matched / len(gt)
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
    return float(f1), float(np.mean(ang_errs)) if ang_errs else 90.0
