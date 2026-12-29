"""Optimizers on Ill-Conditioned Matrix Factorization & Rosenbrock: SGD+Mom, AdamW, Muon (Newton-Schulz), L-BFGS."""
from __future__ import annotations
import numpy as np


def newton_schulz_orthogonalize(G: np.ndarray, steps: int = 5, eps: float = 1e-7) -> np.ndarray:
    """5-step quintic Newton-Schulz polar factor approximation (Keller Jordan Muon)."""
    a, b, c = 3.4445, -4.7750, 2.0315
    X = G.astype(np.float64, copy=True)
    transposed = False
    if X.shape[0] > X.shape[1]:
        X = X.T
        transposed = True
    norm = np.linalg.norm(X) + eps
    X /= norm
    for _ in range(steps):
        A = X @ X.T
        B = b * A + c * (A @ A)
        X = a * X + B @ X
    if transposed:
        X = X.T
    return X


class MatrixFactorizationProblem:
    """Ill-conditioned low-rank matrix factorization: min 0.5 * ||U V^T - M||_F^2."""
    def __init__(self, m: int = 24, n: int = 24, r: int = 4, cond: float = 200.0, seed: int = 0):
        rng = np.random.default_rng(seed)
        Q1, _ = np.linalg.qr(rng.normal(size=(m, r)))
        Q2, _ = np.linalg.qr(rng.normal(size=(n, r)))
        svals = np.geomspace(1.0, 1.0 / cond, r)
        self.M = (Q1 * svals) @ Q2.T
        self.m, self.n, self.r = m, n, r
        self.U0 = rng.normal(0.0, 0.25, size=(m, r))
        self.V0 = rng.normal(0.0, 0.25, size=(n, r))

    def loss_and_grad(self, U: np.ndarray, V: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
        R = U @ V.T - self.M
        loss = 0.5 * float(np.sum(R * R))
        gU = R @ V
        gV = R.T @ U
        return loss, gU, gV


def run_sgd_momentum(prob: MatrixFactorizationProblem, lr: float = 0.08, beta: float = 0.9, max_evals: int = 200):
    U, V = prob.U0.copy(), prob.V0.copy()
    mU, mV = np.zeros_like(U), np.zeros_like(V)
    hist = []
    for ev in range(1, max_evals + 1):
        loss, gU, gV = prob.loss_and_grad(U, V)
        hist.append((ev, loss))
        mU = beta * mU + gU
        mV = beta * mV + gV
        U -= lr * mU
        V -= lr * mV
    return hist


def run_adamw(prob: MatrixFactorizationProblem, lr: float = 0.03, wd: float = 1e-4, max_evals: int = 200):
    U, V = prob.U0.copy(), prob.V0.copy()
    mU, vU = np.zeros_like(U), np.zeros_like(U)
    mV, vV = np.zeros_like(V), np.zeros_like(V)
    b1, b2, eps = 0.9, 0.999, 1e-8
    hist = []
    for t in range(1, max_evals + 1):
        loss, gU, gV = prob.loss_and_grad(U, V)
        hist.append((t, loss))
        mU = b1 * mU + (1 - b1) * gU
        vU = b2 * vU + (1 - b2) * (gU * gU)
        mV = b1 * mV + (1 - b1) * gV
        vV = b2 * vV + (1 - b2) * (gV * gV)
        mU_h, vU_h = mU / (1 - b1 ** t), vU / (1 - b2 ** t)
        mV_h, vV_h = mV / (1 - b1 ** t), vV / (1 - b2 ** t)
        U = U * (1.0 - lr * wd) - lr * mU_h / (np.sqrt(vU_h) + eps)
        V = V * (1.0 - lr * wd) - lr * mV_h / (np.sqrt(vV_h) + eps)
    return hist


def run_muon(prob: MatrixFactorizationProblem, lr: float = 0.03, beta: float = 0.9, max_evals: int = 200):
    U, V = prob.U0.copy(), prob.V0.copy()
    mU, mV = np.zeros_like(U), np.zeros_like(V)
    hist = []
    for ev in range(1, max_evals + 1):
        loss, gU, gV = prob.loss_and_grad(U, V)
        hist.append((ev, loss))
        mU = beta * mU + gU
        mV = beta * mV + gV
        # Nesterov lookahead + Newton-Schulz orthogonalization
        oU = newton_schulz_orthogonalize(gU + beta * mU)
        oV = newton_schulz_orthogonalize(gV + beta * mV)
        U -= lr * oU
        V -= lr * oV
    return hist


def run_lbfgs(prob: MatrixFactorizationProblem, m_hist: int = 10, max_evals: int = 200):
    """Two-loop L-BFGS with Armijo backtracking line search counting every oracle evaluation."""
    U_shape, V_shape = prob.U0.shape, prob.V0.shape
    nU = prob.U0.size

    def pack(U, V):
        return np.concatenate([U.ravel(), V.ravel()])

    def unpack(x):
        return x[:nU].reshape(U_shape), x[nU:].reshape(V_shape)

    def fg(x):
        U, V = unpack(x)
        loss, gU, gV = prob.loss_and_grad(U, V)
        return loss, pack(gU, gV)

    x = pack(prob.U0, prob.V0)
    f, g = fg(x)
    evals = 1
    hist = [(evals, f)]
    s_list: list[np.ndarray] = []
    y_list: list[np.ndarray] = []

    while evals < max_evals:
        q = g.copy()
        alphas = []
        for s, y in reversed(list(zip(s_list, y_list))):
            rho = 1.0 / float(np.dot(y, s))
            a = rho * float(np.dot(s, q))
            alphas.append(a)
            q = q - a * y
        if s_list:
            sy = float(np.dot(s_list[-1], y_list[-1]))
            yy = float(np.dot(y_list[-1], y_list[-1]))
            gamma = sy / max(yy, 1e-12)
        else:
            gamma = 1.0 / max(float(np.linalg.norm(g)), 1.0)
        r = gamma * q
        for (s, y), a in zip(zip(s_list, y_list), reversed(alphas)):
            rho = 1.0 / float(np.dot(y, s))
            b = rho * float(np.dot(y, r))
            r = r + s * (a - b)
        d = -r
        gd = float(np.dot(g, d))
        if gd >= 0.0:
            d = -g
            gd = float(np.dot(g, d))

        step = 1.0
        accepted = False
        for _ in range(10):
            if evals >= max_evals:
                break
            x_new = x + step * d
            f_new, g_new = fg(x_new)
            evals += 1
            hist.append((evals, f_new))
            if f_new <= f + 1e-4 * step * gd:
                accepted = True
                break
            step *= 0.5
        if not accepted:
            break
        s_vec = x_new - x
        y_vec = g_new - g
        if float(np.dot(s_vec, y_vec)) > 1e-12:
            s_list.append(s_vec)
            y_list.append(y_vec)
            if len(s_list) > m_hist:
                s_list.pop(0)
                y_list.pop(0)
        x, f, g = x_new, f_new, g_new
    return hist
