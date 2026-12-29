"""Off-Policy Evaluation (OPE) estimators (V2): unclipped DGP, 2-fold cross-fitted ridge q_hat, ESS diagnostics."""

from __future__ import annotations
import numpy as np


def softmax(logits: np.ndarray, temp: float = 1.0) -> np.ndarray:
    if temp <= 0.0:
        raise ValueError(f"temp must be > 0, got {temp}")
    z = (logits - np.max(logits, axis=-1, keepdims=True)) / temp
    e = np.exp(z)
    return e / np.sum(e, axis=-1, keepdims=True)


def fit_crossfit_qhat(X: np.ndarray, actions: np.ndarray, rewards: np.ndarray, n_arms: int, lam: float = 5.0) -> np.ndarray:
    """2-fold cross-fitted per-arm ridge regression reward estimator (eliminates in-sample leakage)."""
    n, d = X.shape
    X_aug = np.hstack([X, np.ones((n, 1))])
    q_hat = np.zeros((n, n_arms), dtype=np.float64)
    half = n // 2
    folds = [(slice(0, half), slice(half, n)), (slice(half, n), slice(0, half))]
    I_reg = lam * np.eye(d + 1)
    for tr_sl, val_sl in folds:
        X_tr, a_tr, r_tr = X_aug[tr_sl], actions[tr_sl], rewards[tr_sl]
        X_val = X_aug[val_sl]
        for a in range(n_arms):
            mask = a_tr == a
            if np.sum(mask) < 2:
                q_hat[val_sl, a] = float(np.mean(r_tr))
            else:
                Xa, ra = X_tr[mask], r_tr[mask]
                w = np.linalg.solve(Xa.T @ Xa + I_reg, Xa.T @ ra)
                q_hat[val_sl, a] = X_val @ w
    return q_hat


def generate_ope_dataset(
    n: int = 2000,
    n_arms: int = 8,
    d: int = 6,
    log_temp: float = 1.0,
    model_mode: str = "crossfit_ridge",
    model_bias: float = 0.0,
    seed: int = 0,
) -> dict:
    """Contextual bandit OPE dataset with unclipped zero-mean Gaussian noise so E[R|X,A] == q_true."""
    rng = np.random.default_rng(seed)
    X = rng.standard_normal((n, d))
    W_true = rng.standard_normal((n_arms, d)) * 0.8
    q_true = 1.0 / (1.0 + np.exp(-(X @ W_true.T)))

    pi_e = softmax(q_true * 3.5, temp=1.0)
    true_value = float(np.mean(np.sum(pi_e * q_true, axis=1)))

    W_log = W_true * 0.35 + rng.standard_normal((n_arms, d)) * 0.8
    pi_0 = softmax(X @ W_log.T, temp=log_temp)
    pi_0 = np.clip(pi_0, 1e-3, 1.0)
    pi_0 /= np.sum(pi_0, axis=1, keepdims=True)

    cdf = np.cumsum(pi_0, axis=1)
    cdf[:, -1] = 1.0
    u = rng.random(n)[:, None]
    actions = np.argmax(u <= cdf, axis=1)
    r_mean = q_true[np.arange(n), actions]
    # Unclipped zero-mean noise preserves exact unbiasedness E[R|X,A] = q_true(X,A)
    rewards = r_mean + 0.15 * rng.standard_normal(n)

    if model_mode == "crossfit_ridge":
        q_hat = fit_crossfit_qhat(X, actions, rewards, n_arms=n_arms, lam=5.0) + model_bias
    else:
        q_hat = q_true + model_bias + 0.05 * rng.standard_normal(q_true.shape)

    w = pi_e[np.arange(n), actions] / pi_0[np.arange(n), actions]
    ess = float((np.sum(w) ** 2) / max(float(np.sum(w ** 2)), 1e-12))
    return {
        "actions": actions,
        "rewards": rewards,
        "pi_0": pi_0,
        "pi_e": pi_e,
        "q_hat": q_hat,
        "true_value": true_value,
        "ess": ess,
        "max_w": float(np.max(w)),
    }


def _weights(ds: dict) -> np.ndarray:
    n = len(ds["actions"])
    if n == 0:
        raise ValueError("Empty OPE dataset")
    idx = np.arange(n)
    p0 = ds["pi_0"][idx, ds["actions"]]
    if np.any(p0 <= 0.0):
        raise ValueError("Logging propensities pi_0 must be strictly positive")
    return ds["pi_e"][idx, ds["actions"]] / p0


def eval_dm(ds: dict) -> float:
    if len(ds["actions"]) == 0:
        raise ValueError("Empty OPE dataset")
    return float(np.mean(np.sum(ds["pi_e"] * ds["q_hat"], axis=1)))


def eval_ips(ds: dict) -> float:
    w = _weights(ds)
    return float(np.mean(w * ds["rewards"]))


def eval_snips(ds: dict) -> float:
    w = _weights(ds)
    return float(np.sum(w * ds["rewards"]) / max(float(np.sum(w)), 1e-12))


def eval_dr(ds: dict) -> float:
    w = _weights(ds)
    idx = np.arange(len(ds["actions"]))
    dm_term = np.sum(ds["pi_e"] * ds["q_hat"], axis=1)
    q_a = ds["q_hat"][idx, ds["actions"]]
    return float(np.mean(dm_term + w * (ds["rewards"] - q_a)))


def eval_switch_dr(ds: dict, tau: float = 10.0) -> float:
    if tau < 0.0:
        raise ValueError(f"tau must be >= 0, got {tau}")
    w = _weights(ds)
    idx = np.arange(len(ds["actions"]))
    dm_term = np.sum(ds["pi_e"] * ds["q_hat"], axis=1)
    q_a = ds["q_hat"][idx, ds["actions"]]
    use_dr = (w <= tau).astype(np.float64)
    return float(np.mean(dm_term + use_dr * w * (ds["rewards"] - q_a)))
