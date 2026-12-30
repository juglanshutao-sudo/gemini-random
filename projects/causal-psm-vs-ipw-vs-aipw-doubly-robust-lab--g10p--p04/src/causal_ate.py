"""Causal ATE estimators: Naive Diff, Propensity Score Matching (1-NN), Hajek IPW, and AIPW (Doubly Robust)."""
from __future__ import annotations
from typing import Dict, Tuple
import numpy as np
from scipy.optimize import minimize


def _sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -35.0, 35.0)))


def fit_logistic(X: np.ndarray, t: np.ndarray, reg: float = 1e-3) -> np.ndarray:
    """Fit L2-regularized logistic regression with intercept via L-BFGS-B."""
    n, d = X.shape
    Xa = np.column_stack([np.ones(n), X])

    def loss_and_grad(w):
        z = Xa @ w
        loss = np.mean(np.logaddexp(0.0, z) - t * z) + 0.5 * reg * np.dot(w[1:], w[1:])
        p = _sigmoid(z)
        grad = (Xa.T @ (p - t)) / n
        grad[1:] += reg * w[1:]
        return loss, grad

    res = minimize(loss_and_grad, np.zeros(d + 1), jac=True, method="L-BFGS-B")
    return res.x


def predict_propensity(X: np.ndarray, w: np.ndarray, clip: float = 0.02) -> np.ndarray:
    Xa = np.column_stack([np.ones(len(X)), X])
    return np.clip(_sigmoid(Xa @ w), clip, 1.0 - clip)


def fit_ols(X: np.ndarray, y: np.ndarray, reg: float = 1e-4) -> np.ndarray:
    Xa = np.column_stack([np.ones(len(X)), X])
    eye = np.eye(Xa.shape[1])
    eye[0, 0] = 0.0
    return np.linalg.solve(Xa.T @ Xa + reg * eye, Xa.T @ y)


def predict_ols(X: np.ndarray, beta: np.ndarray) -> np.ndarray:
    Xa = np.column_stack([np.ones(len(X)), X])
    return Xa @ beta


def generate_causal_data(n: int, regime: str, true_ate: float = 2.0, seed: int = 0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate (X, T, Y) under 4 specification regimes."""
    rng = np.random.default_rng(seed)
    X = rng.normal(0.0, 1.0, size=(n, 4))

    if regime == "both_correct":
        logit_e = 0.8 * X[:, 0] - 0.6 * X[:, 1] + 0.4 * X[:, 2]
        mu0 = 1.5 * X[:, 0] + 1.0 * X[:, 1] - 0.8 * X[:, 2] + 0.5 * X[:, 3]
    elif regime == "outcome_misspecified":
        logit_e = 0.9 * X[:, 0] - 0.7 * X[:, 1] + 0.5 * X[:, 2]
        mu0 = 1.8 * (X[:, 0] ** 2) - 1.5 * np.sin(X[:, 1] * 2.0) + 1.4 * X[:, 0] * X[:, 1]
    elif regime == "propensity_misspecified":
        logit_e = 1.2 * (X[:, 0] ** 2 - 1.0) - 1.0 * X[:, 0] * X[:, 1] + 0.7 * np.sin(2.0 * X[:, 2])
        mu0 = 2.0 * X[:, 0] + 1.5 * X[:, 1] - 1.2 * X[:, 2] + 0.8 * X[:, 3]
    elif regime == "positivity_stress":
        logit_e = 2.2 * X[:, 0] - 1.8 * X[:, 1] + 1.0 * X[:, 2]
        mu0 = 2.0 * X[:, 0] - 1.5 * X[:, 1] + 0.8 * X[:, 2]
    else:
        raise ValueError(f"Unknown regime: {regime}")

    e_true = _sigmoid(logit_e)
    T = (rng.random(n) < e_true).astype(float)
    Y = mu0 + true_ate * T + rng.normal(0.0, 1.0, size=n)
    return X, T, Y


def estimate_all(X: np.ndarray, T: np.ndarray, Y: np.ndarray, clip: float = 0.02) -> Dict[str, float]:
    """Return Naive, PSM (1-NN with replacement), Hajek IPW, and AIPW ATE estimates."""
    if len(X) < 10 or np.sum(T == 1) < 2 or np.sum(T == 0) < 2:
        raise ValueError("Insufficient treated or control units")
    t1 = T == 1
    t0 = T == 0

    # 1. Naive
    ate_naive = float(np.mean(Y[t1]) - np.mean(Y[t0]))

    # Fit propensity model (linear in X)
    w_ps = fit_logistic(X, T)
    e_hat = predict_propensity(X, w_ps, clip=clip)

    # 2. PSM: 1-NN matching with replacement on estimated propensity score
    e1, y1 = e_hat[t1], Y[t1]
    e0, y0 = e_hat[t0], Y[t0]
    # Sort control/treated propensities for O(n log n) nearest neighbor lookup
    ord0 = np.argsort(e0)
    e0_s, y0_s = e0[ord0], y0[ord0]
    idx0 = np.searchsorted(e0_s, e1)
    idx0_l = np.clip(idx0 - 1, 0, len(e0_s) - 1)
    idx0_r = np.clip(idx0, 0, len(e0_s) - 1)
    choose_r = np.abs(e0_s[idx0_r] - e1) < np.abs(e0_s[idx0_l] - e1)
    y0_match_for_1 = np.where(choose_r, y0_s[idx0_r], y0_s[idx0_l])

    ord1 = np.argsort(e1)
    e1_s, y1_s = e1[ord1], y1[ord1]
    idx1 = np.searchsorted(e1_s, e0)
    idx1_l = np.clip(idx1 - 1, 0, len(e1_s) - 1)
    idx1_r = np.clip(idx1, 0, len(e1_s) - 1)
    choose_r1 = np.abs(e1_s[idx1_r] - e0) < np.abs(e1_s[idx1_l] - e0)
    y1_match_for_0 = np.where(choose_r1, y1_s[idx1_r], y1_s[idx1_l])

    ate_psm = float(np.mean(np.concatenate([y1 - y0_match_for_1, y1_match_for_0 - y0])))

    # 3. Stabilized Hajek IPW
    w1 = T / e_hat
    w0 = (1.0 - T) / (1.0 - e_hat)
    ate_ipw = float(np.sum(w1 * Y) / np.sum(w1) - np.sum(w0 * Y) / np.sum(w0))

    # 4. AIPW (Doubly Robust) with linear outcome models per arm
    b1 = fit_ols(X[t1], Y[t1])
    b0 = fit_ols(X[t0], Y[t0])
    mu1_hat = predict_ols(X, b1)
    mu0_hat = predict_ols(X, b0)
    psi = (mu1_hat - mu0_hat) + T * (Y - mu1_hat) / e_hat - (1.0 - T) * (Y - mu0_hat) / (1.0 - e_hat)
    ate_aipw = float(np.mean(psi))

    return {"Naive": ate_naive, "PSM": ate_psm, "IPW": ate_ipw, "AIPW": ate_aipw}
