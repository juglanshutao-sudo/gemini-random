"""Time-Series Change-Point Detection: Offline PELT, Binary Segmentation, Online CUSUM, Online BOCPD.

V2 remediations:
- Center series xc = x - mean(x) before prefix sums to prevent catastrophic cancellation on large offsets
- Strictly causal streaming cusum_online (zero future peeking; post-alarm warmup buffer)
- Compiled scipy.special.gammaln in bocpd_online (replaces np.vectorize(math.lgamma)) + guarded truncation renorm
- Precision/Recall/F1 + causal detection delay metrics + 0-CP null stationary generator
"""
from __future__ import annotations

import math
import numpy as np
from scipy.special import gammaln


def _seg_cost(p1: np.ndarray, p2: np.ndarray, a: int, b: int, model: str = "normal") -> float:
    n = b - a
    if n <= 1:
        return 0.0
    s1 = float(p1[b] - p1[a])
    s2 = float(p2[b] - p2[a])
    sse = max(s2 - (s1 * s1) / n, 0.0)
    if model == "l2":
        return sse
    return n * math.log(max(sse / n, 1e-8))


def pelt_detect(x: np.ndarray, penalty: float = 18.0, min_size: int = 10, model: str = "normal") -> list[int]:
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    if n < 2 * min_size or min_size <= 0:
        return []
    xc = x - float(np.mean(x))
    p1 = np.concatenate([[0.0], np.cumsum(xc)])
    p2 = np.concatenate([[0.0], np.cumsum(xc * xc)])

    F = np.full(n + 1, np.inf)
    F[0] = -penalty
    prev = [-1] * (n + 1)
    R = [0]

    for t in range(min_size, n + 1):
        best_cost = math.inf
        best_tau = 0
        cand_costs = []
        for tau in R:
            if t - tau < min_size:
                cand_costs.append((tau, math.inf))
                continue
            c = F[tau] + _seg_cost(p1, p2, tau, t, model) + penalty
            cand_costs.append((tau, c))
            if c < best_cost:
                best_cost = c
                best_tau = tau
        F[t] = best_cost
        prev[t] = best_tau
        R = [tau for tau, c in cand_costs if (t - tau < min_size) or (c - penalty <= best_cost)]
        if t >= min_size:
            R.append(t)

    cps = []
    cur = prev[n]
    while cur > 0:
        cps.append(cur)
        cur = prev[cur]
    return sorted(cps)


def binseg_detect(x: np.ndarray, penalty: float = 18.0, min_size: int = 10, model: str = "normal") -> list[int]:
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    if n < 2 * min_size or min_size <= 0:
        return []
    xc = x - float(np.mean(x))
    p1 = np.concatenate([[0.0], np.cumsum(xc)])
    p2 = np.concatenate([[0.0], np.cumsum(xc * xc)])
    cps: list[int] = []

    def split(a: int, b: int):
        if b - a < 2 * min_size:
            return
        base = _seg_cost(p1, p2, a, b, model)
        best_gain = 0.0
        best_k = -1
        for k in range(a + min_size, b - min_size + 1):
            gain = base - (_seg_cost(p1, p2, a, k, model) + _seg_cost(p1, p2, k, b, model))
            if gain > best_gain:
                best_gain = gain
                best_k = k
        if best_k != -1 and best_gain > penalty:
            cps.append(best_k)
            split(a, best_k)
            split(best_k, b)

    split(0, n)
    return sorted(cps)


def cusum_online(x: np.ndarray, threshold: float = 7.0, drift: float = 0.5, warmup: int = 20) -> list[int]:
    """Strictly causal two-sided Page CUSUM (streaming post-alarm warmup buffer, zero lookahead)."""
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    if n <= warmup or warmup <= 1:
        return []
    cps: list[int] = []
    buf: list[float] = []
    mu = 0.0
    sd = 1.0
    gp = 0.0
    gm = 0.0
    warming = True

    for t in range(n):
        val = float(x[t])
        if warming:
            buf.append(val)
            if len(buf) >= warmup:
                arr = np.asarray(buf, dtype=np.float64)
                mu = float(np.mean(arr))
                sd = float(np.std(arr)) + 1e-6
                gp = 0.0
                gm = 0.0
                warming = False
            continue
        z = (val - mu) / sd
        gp = max(0.0, gp + z - drift)
        gm = max(0.0, gm - z - drift)
        if gp > threshold or gm > threshold:
            cps.append(t)
            buf = [val]
            warming = True
            gp = 0.0
            gm = 0.0
    return cps


def bocpd_online(
    x: np.ndarray,
    hazard: float = 1.0 / 100.0,
    mu0: float = 0.0,
    kappa0: float = 0.1,
    alpha0: float = 1.0,
    beta0: float = 1.0,
    prob_thresh: float = 0.45,
    min_gap: int = 15,
    max_run_len: int = 250,
) -> list[int]:
    """Bayesian Online Change-Point Detection (Adams & MacKay 2007) with NIG conjugate prior."""
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    if n == 0:
        return []
    R = np.array([1.0], dtype=np.float64)
    mu = np.array([mu0], dtype=np.float64)
    kappa = np.array([kappa0], dtype=np.float64)
    alpha = np.array([alpha0], dtype=np.float64)
    beta = np.array([beta0], dtype=np.float64)

    cps: list[int] = []
    last_cp = -min_gap

    for t in range(n):
        xt = float(x[t])
        df = 2.0 * alpha
        scale = np.sqrt(beta * (kappa + 1.0) / (alpha * kappa))
        z = (xt - mu) / np.maximum(scale, 1e-8)
        log_pdf = (
            gammaln(0.5 * (df + 1.0))
            - gammaln(0.5 * df)
            - 0.5 * np.log(df * np.pi)
            - np.log(np.maximum(scale, 1e-8))
            - 0.5 * (df + 1.0) * np.log1p((z * z) / df)
        )
        pred = np.exp(np.clip(log_pdf, -50.0, 50.0))

        growth = R * pred * (1.0 - hazard)
        cp_prob = float(np.sum(R * pred * hazard))
        R_new = np.empty(len(R) + 1, dtype=np.float64)
        R_new[0] = cp_prob
        R_new[1:] = growth
        denom = float(np.sum(R_new))
        if denom > 1e-300:
            R_new /= denom
        else:
            R_new[:] = 0.0
            R_new[0] = 1.0

        short_mass = float(np.sum(R_new[: min(6, len(R_new))]))
        if t >= 15 and short_mass > prob_thresh and (t - last_cp) >= min_gap:
            cps.append(t)
            last_cp = t

        kappa_n = kappa + 1.0
        mu_n = (kappa * mu + xt) / kappa_n
        alpha_n = alpha + 0.5
        beta_n = beta + (kappa * (xt - mu) ** 2) / (2.0 * kappa_n)

        mu = np.concatenate([[mu0], mu_n])
        kappa = np.concatenate([[kappa0], kappa_n])
        alpha = np.concatenate([[alpha0], alpha_n])
        beta = np.concatenate([[beta0], beta_n])

        if len(R_new) > max_run_len:
            R_new = R_new[:max_run_len]
            s_trunc = float(np.sum(R_new))
            if s_trunc > 1e-300:
                R_new /= s_trunc
            else:
                R_new[:] = 0.0
                R_new[0] = 1.0
            mu, kappa, alpha, beta = mu[:max_run_len], kappa[:max_run_len], alpha[:max_run_len], beta[:max_run_len]
        R = R_new
    return cps


def evaluate_detections(true_cps: list[int], pred_cps: list[int], margin: int = 14, causal_only: bool = False) -> dict:
    """Compute Precision, Recall, F1, false_positives, and mean detection delay."""
    if not true_cps and not pred_cps:
        return {"precision": 1.0, "recall": 1.0, "f1": 1.0, "fp": 0, "delay_mean": 0.0}
    if not true_cps:
        return {"precision": 0.0, "recall": 1.0, "f1": 0.0, "fp": len(pred_cps), "delay_mean": float("nan")}
    if not pred_cps:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0, "fp": 0, "delay_mean": float("nan")}
    used = set()
    tp = 0
    delays = []
    for t in true_cps:
        best_i = None
        best_d = margin + 1
        for i, p in enumerate(pred_cps):
            if i in used:
                continue
            diff = p - t
            if causal_only and diff < 0:
                continue
            d = abs(diff)
            if d <= margin and d < best_d:
                best_d = d
                best_i = i
        if best_i is not None:
            used.add(best_i)
            tp += 1
            delays.append(abs(pred_cps[best_i] - t))
    prec = tp / len(pred_cps)
    rec = tp / len(true_cps)
    f1 = 2.0 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
    return {
        "precision": float(prec),
        "recall": float(rec),
        "f1": float(f1),
        "fp": len(pred_cps) - tp,
        "delay_mean": float(np.mean(delays)) if delays else float("nan"),
    }


def f1_within_margin(true_cps: list[int], pred_cps: list[int], margin: int = 12) -> float:
    return evaluate_detections(true_cps, pred_cps, margin=margin, causal_only=False)["f1"]


def make_series(kind: str, seed: int = 0) -> tuple[np.ndarray, list[int]]:
    rng = np.random.default_rng(seed)
    if kind == "mean_shift":
        x = np.concatenate([
            rng.normal(0.0, 0.6, 80),
            rng.normal(2.2, 0.6, 80),
            rng.normal(-0.8, 0.6, 80),
            rng.normal(1.6, 0.6, 80),
        ])
        return x, [80, 160, 240]
    if kind == "variance_shift":
        x = np.concatenate([
            rng.normal(0.0, 0.4, 80),
            rng.normal(0.0, 2.2, 80),
            rng.normal(0.0, 0.4, 80),
            rng.normal(0.0, 2.4, 80),
        ])
        return x, [80, 160, 240]
    if kind == "null_stationary":
        return rng.normal(0.0, 1.0, 320), []
    raise ValueError(f"Unknown series kind: {kind}")
