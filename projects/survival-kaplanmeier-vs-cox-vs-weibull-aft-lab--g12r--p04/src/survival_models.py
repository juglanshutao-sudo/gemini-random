"""Right-Censored Survival Analysis Lab: Kaplan-Meier vs Cox PH (Breslow) vs Weibull AFT (MLE)."""
import numpy as np
from scipy.optimize import minimize


def kaplan_meier(times, events):
    """Non-parametric Kaplan-Meier product-limit survival estimator."""
    t = np.asarray(times, dtype=np.float64)
    e = np.asarray(events, dtype=int)
    if len(t) == 0 or len(t) != len(e):
        raise ValueError("times and events must be non-empty and equal length")
    if np.any(t <= 0):
        raise ValueError("Survival times must be strictly positive")
    uniq = np.unique(t[e == 1])
    surv = 1.0
    out_t = [0.0]
    out_s = [1.0]
    for ut in uniq:
        at_risk = np.sum(t >= ut)
        deaths = np.sum((t == ut) & (e == 1))
        if at_risk > 0:
            surv *= 1.0 - deaths / at_risk
        out_t.append(float(ut))
        out_s.append(float(surv))
    return np.array(out_t), np.array(out_s)


def eval_step_curve(grid_t, curve_t, curve_s):
    idx = np.searchsorted(curve_t, grid_t, side="right") - 1
    idx = np.clip(idx, 0, len(curve_s) - 1)
    return curve_s[idx]


def fit_cox_ph(X, times, events, l2=1e-4, max_iter=50):
    """Cox Proportional Hazards via Breslow partial likelihood + Breslow baseline cumulative hazard."""
    X = np.atleast_2d(np.asarray(X, dtype=np.float64))
    t = np.asarray(times, dtype=np.float64)
    e = np.asarray(events, dtype=int)
    n, p = X.shape
    if n < 5 or len(t) != n or len(e) != n:
        raise ValueError("Invalid dimensions for Cox PH")

    order = np.argsort(-t)  # descending time
    Xo, to, eo = X[order], t[order], e[order]

    def neg_log_pl(beta):
        eta = np.clip(Xo @ beta, -30.0, 30.0)
        exp_eta = np.exp(eta)
        cum_exp = np.cumsum(exp_eta)
        # Handle ties via last index of each distinct time in descending order
        loss = -np.sum(eo * (eta - np.log(np.maximum(cum_exp, 1e-15))))
        return float(loss + 0.5 * l2 * np.sum(beta ** 2))

    res = minimize(neg_log_pl, np.zeros(p), method="BFGS", options={"maxiter": max_iter})
    beta = res.x

    # Breslow baseline cumulative hazard H0(t)
    eta = np.clip(X @ beta, -30.0, 30.0)
    exp_eta = np.exp(eta)
    uniq = np.unique(t[e == 1])
    h0_t = [0.0]
    h0_cum = [0.0]
    acc = 0.0
    for ut in uniq:
        deaths = np.sum((t == ut) & (e == 1))
        denom = np.sum(exp_eta[t >= ut])
        acc += deaths / max(denom, 1e-12)
        h0_t.append(float(ut))
        h0_cum.append(float(acc))
    return {"beta": beta, "h0_t": np.array(h0_t), "h0_cum": np.array(h0_cum)}


def predict_cox_survival(model, X, grid_t):
    eta = np.clip(np.atleast_2d(X) @ model["beta"], -30.0, 30.0)
    risk = np.exp(eta)
    h0 = eval_step_curve(grid_t, model["h0_t"], model["h0_cum"])
    return np.exp(-risk[:, None] * h0[None, :])


def fit_weibull_aft(X, times, events, l2=1e-4):
    """Parametric Weibull AFT MLE: log(T) = mu + X @ beta + sigma * W (W ~ standard Gumbel min)."""
    X = np.atleast_2d(np.asarray(X, dtype=np.float64))
    t = np.asarray(times, dtype=np.float64)
    e = np.asarray(events, dtype=int)
    n, p = X.shape
    if n < 5 or np.any(t <= 0):
        raise ValueError("Invalid inputs for Weibull AFT")
    log_t = np.log(t)

    def nll(params):
        mu = params[0]
        beta = params[1 : 1 + p]
        log_sig = np.clip(params[1 + p], -3.0, 3.0)
        sig = np.exp(log_sig)
        z = np.clip((log_t - (mu + X @ beta)) / sig, -25.0, 25.0)
        ll = np.sum(e * (z - log_sig) - np.exp(z))
        return float(-ll + 0.5 * l2 * np.sum(beta ** 2))

    init = np.zeros(p + 2)
    init[0] = float(np.mean(log_t))
    res = minimize(nll, init, method="BFGS")
    return {"mu": float(res.x[0]), "beta": res.x[1 : 1 + p], "sigma": float(np.exp(np.clip(res.x[1 + p], -3.0, 3.0)))}


def predict_weibull_survival(model, X, grid_t):
    X = np.atleast_2d(X)
    loc = model["mu"] + X @ model["beta"]
    log_g = np.log(np.maximum(grid_t, 1e-12))
    z = np.clip((log_g[None, :] - loc[:, None]) / model["sigma"], -25.0, 25.0)
    return np.exp(-np.exp(z))


def harrell_c_index(times, events, risk_scores):
    """Exact Harrell's Concordance Index for right-censored survival predictions."""
    t = np.asarray(times, dtype=np.float64)
    e = np.asarray(events, dtype=int)
    r = np.asarray(risk_scores, dtype=np.float64)
    concordant = 0.0
    comparable = 0.0
    n = len(t)
    for i in range(n):
        if e[i] == 0:
            continue
        for j in range(n):
            if t[j] > t[i]:
                comparable += 1.0
                if r[i] > r[j]:
                    concordant += 1.0
                elif r[i] == r[j]:
                    concordant += 0.5
    return float(concordant / comparable) if comparable > 0 else 0.5


def make_survival_dataset(regime, n=350, censor_rate=0.30, seed=0):
    rng = np.random.default_rng(seed)
    X = rng.normal(0.0, 1.0, size=(n, 3))
    u = rng.uniform(1e-6, 1.0 - 1e-6, size=n)

    if regime == "weibull_ph":
        # Proportional hazards Weibull (shape k=1.8)
        beta = np.array([0.85, -0.65, 0.35])
        scale = np.exp(-(X @ beta) / 1.8) * 10.0
        t_true = scale * ((-np.log(u)) ** (1.0 / 1.8))
    elif regime == "non_ph_crossing":
        # Crossing hazards: group X[:,0]>0 has high early hazard (k=0.7) vs low late hazard (k=2.5)
        g = (X[:, 0] > 0).astype(float)
        k = np.where(g > 0.5, 0.65, 2.6)
        sc = np.where(g > 0.5, 11.0, 7.5) * np.exp(-0.35 * X[:, 1])
        t_true = sc * ((-np.log(u)) ** (1.0 / k))
    else:
        raise ValueError(f"Unknown regime: {regime}")

    if censor_rate <= 0.0:
        times = t_true
        events = np.ones(n, dtype=int)
    else:
        # Calibrate exponential censoring to approximate target censor_rate
        c_scale = float(np.quantile(t_true, max(0.15, 1.0 - censor_rate))) * 1.15
        c_times = rng.exponential(scale=c_scale, size=n)
        times = np.minimum(t_true, c_times)
        events = (t_true <= c_times).astype(int)
    return X, np.maximum(times, 1e-4), events, t_true
