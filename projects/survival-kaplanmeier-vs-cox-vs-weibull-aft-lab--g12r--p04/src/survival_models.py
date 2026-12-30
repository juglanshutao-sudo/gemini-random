"""Right-Censored Survival Analysis: Kaplan-Meier, Cox PH (Exact Breslow Ties), Weibull AFT, Uno IPCW C-index."""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize


def _validate_survival(X: np.ndarray | None, times: np.ndarray, events: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    t = np.asarray(times, dtype=np.float64)
    e = np.asarray(events, dtype=np.int64)
    if t.ndim != 1 or e.ndim != 1 or len(t) == 0 or len(t) != len(e):
        raise ValueError("times and events must be non-empty 1D arrays of equal length")
    if not np.all(np.isfinite(t)) or np.any(t <= 0):
        raise ValueError("times must be strictly positive and finite")
    if not np.all((e == 0) | (e == 1)):
        raise ValueError("events must be binary {0, 1}")
    if X is not None:
        X_arr = np.asarray(X, dtype=np.float64)
        if X_arr.ndim != 2 or len(X_arr) != len(t) or not np.all(np.isfinite(X_arr)):
            raise ValueError("X must be finite 2D array matching len(times)")
    return t, e


def kaplan_meier(times: np.ndarray, events: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Product-limit Kaplan-Meier estimator."""
    t, e = _validate_survival(None, times, events)
    uniq_t = np.sort(np.unique(t[e == 1]))
    s = 1.0
    out_t = [0.0]
    out_s = [1.0]
    for ut in uniq_t:
        at_risk = int(np.sum(t >= ut))
        d = int(np.sum((t == ut) & (e == 1)))
        if at_risk > 0:
            s *= 1.0 - d / at_risk
        out_t.append(float(ut))
        out_s.append(float(s))
    return np.array(out_t), np.array(out_s)


def eval_step_curve(curve_t: np.ndarray, curve_s: np.ndarray, query_t: np.ndarray) -> np.ndarray:
    if len(curve_t) == 0 or len(curve_t) != len(curve_s):
        raise ValueError("curve_t and curve_s must be non-empty and equal length")
    idx = np.searchsorted(curve_t, query_t, side="right") - 1
    idx = np.clip(idx, 0, len(curve_s) - 1)
    return curve_s[idx]


def cox_breslow_neg_log_partial_likelihood(
    beta: np.ndarray, X: np.ndarray, times: np.ndarray, events: np.ndarray, l2: float = 0.0
) -> float:
    """Exact Breslow negative log partial likelihood grouping all tied event times."""
    t, e = _validate_survival(X, times, events)
    eta = X @ beta
    # Stable max-shifted log-sum-exp per distinct event time
    uniq_ev_t = np.unique(t[e == 1])
    loss = -float(np.sum(e * eta))
    for ut in uniq_ev_t:
        d_k = int(np.sum((t == ut) & (e == 1)))
        risk_eta = eta[t >= ut]
        m = float(np.max(risk_eta))
        lse = m + float(np.log(np.sum(np.exp(risk_eta - m))))
        loss += d_k * lse
    return loss + 0.5 * l2 * float(np.dot(beta, beta))


def fit_cox_ph(X: np.ndarray, times: np.ndarray, events: np.ndarray, l2: float = 1e-4) -> dict:
    """Cox PH via exact Breslow partial likelihood with analytical gradient."""
    t, e = _validate_survival(X, times, events)
    X = np.asarray(X, dtype=np.float64)
    n, p = X.shape

    order = np.argsort(-t, kind="mergesort")
    Xo, to, eo = X[order], t[order], e[order]
    # Precompute last index in descending order for every unique event time (exact Breslow ties)
    uniq_ev_t = np.unique(to[eo == 1])[::-1]
    tie_groups = []
    for ut in uniq_ev_t:
        d_k = int(np.sum((to == ut) & (eo == 1)))
        last_idx = int(np.searchsorted(-to, -ut, side="right") - 1)
        tie_groups.append((d_k, last_idx))

    def nll_and_grad(beta: np.ndarray) -> tuple[float, np.ndarray]:
        eta = Xo @ beta
        m = float(np.max(eta))
        exp_eta = np.exp(eta - m)
        cum_exp = np.cumsum(exp_eta)
        cum_Xexp = np.cumsum(Xo * exp_eta[:, None], axis=0)

        loss = -float(np.sum(eo * eta)) + 0.5 * l2 * float(np.dot(beta, beta))
        grad = -(Xo.T @ eo) + l2 * beta
        for d_k, idx in tie_groups:
            denom = max(float(cum_exp[idx]), 1e-300)
            loss += d_k * (m + np.log(denom))
            grad += d_k * (cum_Xexp[idx] / denom)
        return float(loss), grad

    res = minimize(nll_and_grad, np.zeros(p), jac=True, method="BFGS", options={"maxiter": 100})
    beta = res.x

    # Breslow baseline cumulative hazard H0(t)
    eta_all = X @ beta
    m_all = float(np.max(eta_all))
    exp_eta = np.exp(eta_all - m_all)
    uniq_t = np.sort(np.unique(t[e == 1]))
    h0_t = [0.0]
    h0_cum = [0.0]
    cum = 0.0
    for ut in uniq_t:
        d_k = int(np.sum((t == ut) & (e == 1)))
        risk_sum = float(np.sum(exp_eta[t >= ut])) * np.exp(m_all)
        cum += d_k / max(risk_sum, 1e-300)
        h0_t.append(float(ut))
        h0_cum.append(float(cum))
    return {"beta": beta, "h0_t": np.array(h0_t), "h0_cum": np.array(h0_cum), "converged": bool(res.success)}


def predict_cox_survival(model: dict, X: np.ndarray, query_t: np.ndarray) -> np.ndarray:
    h0 = eval_step_curve(model["h0_t"], model["h0_cum"], query_t)
    hr = np.exp(np.clip(X @ model["beta"], -30.0, 30.0))
    return np.exp(-np.outer(hr, h0))


def fit_weibull_aft(X: np.ndarray, times: np.ndarray, events: np.ndarray, l2: float = 1e-4) -> dict:
    """Parametric Weibull AFT: log(T) = mu + X @ beta + sigma * W (Gumbel min) via L-BFGS-B."""
    t, e = _validate_survival(X, times, events)
    X = np.asarray(X, dtype=np.float64)
    n, p = X.shape
    log_t = np.log(t)

    def nll(theta: np.ndarray) -> float:
        mu = theta[0]
        beta = theta[1 : 1 + p]
        log_sig = theta[1 + p]
        sig = np.exp(log_sig)
        z = np.clip((log_t - mu - X @ beta) / sig, -30.0, 30.0)
        ll = np.sum(e * (z - log_sig) - np.exp(z))
        return float(-ll + 0.5 * l2 * np.dot(beta, beta))

    init = np.zeros(p + 2)
    init[0] = float(np.mean(log_t))
    bounds = [(None, None)] * (1 + p) + [(-3.0, 3.0)]
    res = minimize(nll, init, method="L-BFGS-B", bounds=bounds, options={"maxiter": 150})
    return {
        "mu": float(res.x[0]),
        "beta": res.x[1 : 1 + p],
        "sigma": float(np.exp(res.x[1 + p])),
        "converged": bool(res.success),
    }


def predict_weibull_survival(model: dict, X: np.ndarray, query_t: np.ndarray) -> np.ndarray:
    log_qt = np.log(np.maximum(query_t, 1e-12))
    loc = model["mu"] + X @ model["beta"]
    z = (log_qt[None, :] - loc[:, None]) / model["sigma"]
    return np.exp(-np.exp(np.clip(z, -30.0, 30.0)))


def harrell_c_index(times: np.ndarray, events: np.ndarray, risk_scores: np.ndarray) -> float:
    """Standard Harrell's concordance index (higher risk_score => shorter survival)."""
    t, e = _validate_survival(None, times, events)
    r = np.asarray(risk_scores, dtype=np.float64)
    concordant = 0.0
    permissible = 0.0
    n = len(t)
    for i in range(n):
        if e[i] == 0:
            continue
        for j in range(n):
            if t[j] > t[i]:
                permissible += 1.0
                if r[i] > r[j]:
                    concordant += 1.0
                elif r[i] == r[j]:
                    concordant += 0.5
    return float(concordant / permissible) if permissible > 0 else 0.5


def uno_ipcw_c_index(
    train_times: np.ndarray,
    train_events: np.ndarray,
    test_times: np.ndarray,
    test_events: np.ndarray,
    risk_scores: np.ndarray,
    tau: float | None = None,
) -> float:
    """Uno's IPCW C-index weighting comparable pairs by 1 / G(t_i)^2 (KM of censoring)."""
    tr_t, tr_e = _validate_survival(None, train_times, train_events)
    te_t, te_e = _validate_survival(None, test_times, test_events)
    r = np.asarray(risk_scores, dtype=np.float64)
    # Estimate censoring survival G(t) = P(C > t) via KM with flipped event indicator
    g_t, g_s = kaplan_meier(tr_t, 1 - tr_e)
    if tau is None:
        tau = float(np.percentile(te_t, 90))

    num = 0.0
    den = 0.0
    n = len(te_t)
    g_vals = np.maximum(eval_step_curve(g_t, g_s, te_t), 0.05)
    for i in range(n):
        if te_e[i] == 0 or te_t[i] > tau:
            continue
        w = 1.0 / (g_vals[i] ** 2)
        for j in range(n):
            if te_t[j] > te_t[i]:
                den += w
                if r[i] > r[j]:
                    num += w
                elif r[i] == r[j]:
                    num += 0.5 * w
    return float(num / den) if den > 0 else 0.5


def generate_survival_data(
    n: int = 500, regime: str = "weibull_ph", censor_rate: float = 0.30, seed: int = 0
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Generate right-censored survival data across 3 distinct regimes:
    - weibull_ph: constant shape Weibull (both Cox PH and Weibull AFT well-specified)
    - bimodal_ph: piecewise-constant non-Weibull PH baseline hazard (Cox PH > Weibull AFT)
    - non_ph_crossing: crossing hazards where Cox PH fails
    Returns (X, obs_t, events, true_t, oracle_risk).
    """
    rng = np.random.default_rng(seed)
    X = rng.normal(0.0, 1.0, size=(n, 3))
    u = np.clip(rng.uniform(1e-6, 1.0 - 1e-6, size=n), 1e-6, 1.0 - 1e-6)
    neg_log_u = -np.log(u)

    if regime == "weibull_ph":
        beta_true = np.array([0.85, -0.65, 0.35])
        eta = X @ beta_true
        shape = 1.8
        scale = 10.0
        true_t = scale * (neg_log_u / np.exp(eta)) ** (1.0 / shape)
        oracle_risk = eta
    elif regime == "bimodal_ph":
        # Piecewise-constant PH hazard: low hazard on [0, 6), 10x jump on [6, 10), low after 10
        # Cox PH captures arbitrary H0(t) semi-parametrically; Weibull AFT assumes monotonic power hazard
        beta_true = np.array([0.90, -0.70, 0.40])
        eta = X @ beta_true
        target_H0 = neg_log_u / np.exp(eta)
        # H0(t): 0.04*t for t<=6 (max 0.24), 0.24 + 0.45*(t-6) for 6<t<=10 (max 2.04), 2.04 + 0.05*(t-10) for t>10
        true_t = np.where(
            target_H0 <= 0.24,
            target_H0 / 0.04,
            np.where(target_H0 <= 2.04, 6.0 + (target_H0 - 0.24) / 0.45, 10.0 + (target_H0 - 2.04) / 0.05),
        )
        oracle_risk = eta
    elif regime == "non_ph_crossing":
        # Group A (X[:,0] > 0): high early hazard (shape=0.55); Group B: low early then steep late (shape=3.2)
        group = (X[:, 0] > 0).astype(float)
        true_t = np.where(
            group > 0.5,
            8.5 * (neg_log_u ** (1.0 / 0.55)) * np.exp(-0.25 * X[:, 1]),
            9.5 * (neg_log_u ** (1.0 / 3.2)) * np.exp(-0.25 * X[:, 1]),
        )
        oracle_risk = -true_t  # rank-exact oracle
    else:
        raise ValueError(f"Unknown regime: {regime!r}")

    true_t = np.maximum(true_t, 1e-4)
    if censor_rate <= 0.0:
        return X, true_t, np.ones(n, dtype=int), true_t, oracle_risk
    q = np.quantile(true_t, max(0.08, 1.0 - censor_rate))
    c_time = rng.uniform(0.25 * q, 1.45 * q, size=n)
    obs_t = np.minimum(true_t, c_time)
    events = (true_t <= c_time).astype(int)
    return X, obs_t, events, true_t, oracle_risk
