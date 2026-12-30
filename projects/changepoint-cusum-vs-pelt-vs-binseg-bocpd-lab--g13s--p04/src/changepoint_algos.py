"""Change-Point Detection: Exact PELT, Binary Segmentation, Online CUSUM, and NIG-BOCPD."""
from __future__ import annotations

import math
import numpy as np


def _segment_cost_normal(prefix_s1: np.ndarray, prefix_s2: np.ndarray, a: int, b: int, model: str = "l2") -> float:
    n = b - a
    if n <= 1:
        return 0.0
    s1 = prefix_s1[b] - prefix_s1[a]
    s2 = prefix_s2[b] - prefix_s2[a]
    sse = max(s2 - (s1 * s1) / n, 1e-12)
    if model == "l2":
        return float(sse)
    if model == "normal":
        return float(n * math.log(max(sse / n, 1e-8)))
    raise ValueError(f"Unknown cost model: {model}")


def pelt_detect(x: np.ndarray, penalty: float = 15.0, min_size: int = 8, model: str = "normal") -> list[int]:
    """Pruned Exact Linear Time (Killick et al. 2012) offline change-point detection."""
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    p1 = np.concatenate([[0.0], np.cumsum(x)])
    p2 = np.concatenate([[0.0], np.cumsum(x * x)])

    F = np.full(n + 1, np.inf)
    F[0] = -penalty
    prev = np.zeros(n + 1, dtype=int)
    R = [0]

    for t in range(min_size, n + 1):
        best_cost = np.inf
        best_tau = 0
        costs = []
        for tau in R:
            if t - tau < min_size:
                continue
            c = F[tau] + _segment_cost_normal(p1, p2, tau, t, model) + penalty
            costs.append((tau, c))
            if c < best_cost:
                best_cost = c
                best_tau = tau
        F[t] = best_cost
        prev[t] = best_tau
        # PELT pruning: drop tau if F[tau] + cost(tau, t) > F[t]
        new_R = [tau for tau, c in costs if (c - penalty) <= best_cost]
        if t - min_size + 1 >= min_size:
            new_R.append(t - min_size + 1)
        R = sorted(set(new_R))

    cps = []
    cur = n
    while prev[cur] > 0:
        cur = int(prev[cur])
        cps.append(cur)
    cps.reverse()
    return cps


def binseg_detect(x: np.ndarray, penalty: float = 15.0, min_size: int = 8, model: str = "normal") -> list[int]:
    """Greedy Offline Binary Segmentation."""
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    p1 = np.concatenate([[0.0], np.cumsum(x)])
    p2 = np.concatenate([[0.0], np.cumsum(x * x)])
    cps: list[int] = []

    def split(a: int, b: int) -> None:
        if b - a < 2 * min_size:
            return
        base = _segment_cost_normal(p1, p2, a, b, model)
        best_gain = -1.0
        best_t = -1
        for t in range(a + min_size, b - min_size + 1):
            gain = base - (_segment_cost_normal(p1, p2, a, t, model) + _segment_cost_normal(p1, p2, t, b, model))
            if gain > best_gain:
                best_gain = gain
                best_t = t
        if best_gain > penalty and best_t != -1:
            cps.append(best_t)
            split(a, best_t)
            split(best_t, b)

    split(0, n)
    return sorted(cps)


def cusum_online(x: np.ndarray, threshold: float = 8.0, drift: float = 0.5, warmup: int = 20) -> list[int]:
    """Online Two-Sided Page CUSUM for mean-shift detection."""
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    if n <= warmup:
        return []
    mu = float(np.mean(x[:warmup]))
    sd = max(float(np.std(x[:warmup])), 1e-3)
    gp = 0.0
    gn = 0.0
    cps = []
    last_cp = warmup
    for t in range(warmup, n):
        z = (x[t] - mu) / sd
        gp = max(0.0, gp + z - drift)
        gn = max(0.0, gn - z - drift)
        if gp > threshold or gn > threshold:
            cps.append(t)
            gp = 0.0
            gn = 0.0
            # Re-estimate local baseline from recent window
            end = min(n, t + warmup)
            if end - t >= 5:
                mu = float(np.mean(x[t:end]))
                sd = max(float(np.std(x[t:end])), 1e-3)
            last_cp = t
    return cps


def bocpd_online(x: np.ndarray, hazard: float = 1.0 / 120.0, prob_thresh: float = 0.45) -> list[int]:
    """Bayesian Online Change-Point Detection (Adams & MacKay 2007) with Normal-Inverse-Gamma conjugate prior."""
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    mu0, kappa0, alpha0, beta0 = 0.0, 0.1, 1.0, 1.0

    R = np.array([1.0], dtype=np.float64)
    mu = np.array([mu0])
    kappa = np.array([kappa0])
    alpha = np.array([alpha0])
    beta = np.array([beta0])

    cps = []
    last_cp = -20
    for t in range(n):
        xt = x[t]
        df = 2.0 * alpha
        scale2 = beta * (kappa + 1.0) / (alpha * kappa)
        # Log Student-t predictive density
        z2 = ((xt - mu) ** 2) / (df * np.maximum(scale2, 1e-12))
        log_pred = (
            np.vectorize(math.lgamma)(0.5 * (df + 1.0))
            - np.vectorize(math.lgamma)(0.5 * df)
            - 0.5 * np.log(df * np.pi * np.maximum(scale2, 1e-12))
            - 0.5 * (df + 1.0) * np.log1p(z2)
        )
        pred = np.exp(log_pred - np.max(log_pred))

        growth = R * pred * (1.0 - hazard)
        cp_mass = float(np.sum(R * pred) * hazard)
        R_new = np.empty(len(R) + 1, dtype=np.float64)
        R_new[0] = cp_mass
        R_new[1:] = growth
        R_new /= max(float(np.sum(R_new)), 1e-300)

        # Detect change when posterior mass on short run-lengths (r <= 5) spikes
        short_mass = float(np.sum(R_new[: min(6, len(R_new))]))
        if t >= 15 and short_mass > prob_thresh and (t - last_cp) >= 18:
            cps.append(t)
            last_cp = t

        # Update NIG hyperparameters
        kappa_new = np.concatenate([[kappa0], kappa + 1.0])
        mu_new = np.concatenate([[mu0], (kappa * mu + xt) / (kappa + 1.0)])
        alpha_new = np.concatenate([[alpha0], alpha + 0.5])
        beta_new = np.concatenate([[beta0], beta + 0.5 * kappa * ((xt - mu) ** 2) / (kappa + 1.0)])
        # Prune tail run-lengths > 250 for O(1) per-step cost
        if len(R_new) > 250:
            R_new = R_new[:250]
            R_new /= np.sum(R_new)
            kappa_new, mu_new, alpha_new, beta_new = kappa_new[:250], mu_new[:250], alpha_new[:250], beta_new[:250]
        R, mu, kappa, alpha, beta = R_new, mu_new, kappa_new, alpha_new, beta_new
    return cps


def f1_within_margin(true_cps: list[int], pred_cps: list[int], margin: int = 12) -> float:
    if not true_cps and not pred_cps:
        return 1.0
    if not true_cps or not pred_cps:
        return 0.0
    matched = set()
    tp = 0
    for p in pred_cps:
        for idx, t in enumerate(true_cps):
            if idx not in matched and abs(p - t) <= margin:
                matched.add(idx)
                tp += 1
                break
    prec = tp / len(pred_cps)
    rec = tp / len(true_cps)
    return 2.0 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0


def generate_series(regime: str, seed: int = 0) -> tuple[np.ndarray, list[int]]:
    rng = np.random.default_rng(seed)
    cps = [80, 160, 240]
    if regime == "mean_shift":
        segs = [rng.normal(0.0, 1.0, 80), rng.normal(2.2, 1.0, 80), rng.normal(-0.8, 1.0, 80), rng.normal(1.8, 1.0, 80)]
        return np.concatenate(segs), cps
    if regime == "variance_shift":
        segs = [rng.normal(0.0, 0.5, 80), rng.normal(0.0, 2.5, 80), rng.normal(0.0, 0.5, 80), rng.normal(0.0, 2.2, 80)]
        return np.concatenate(segs), cps
    raise ValueError(f"Unknown regime: {regime}")
