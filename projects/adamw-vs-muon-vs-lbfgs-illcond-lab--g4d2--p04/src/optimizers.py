"""Optimizers (V2): Cosine-Decay SGD+Mom, AdamW, Muon (NS-5), and finite-guarded L-BFGS."""
from __future__ import annotations
import math
import numpy as np


def newton_schulz_orthogonalize(G: np.ndarray, steps: int = 5, eps: float = 1e-7) -> np.ndarray:
    """5-step quintic Newton-Schulz approximate polar factor (Keller Jordan Muon; singular values ~[0.65, 1.15])."""
    a, b, c = 3.4445, -4.7750, 2.0315
    X = G.astype(np.float64, copy=True)
    transposed = False
    if X.shape[0] > X.shape[1]:
        X = X.T
        transposed = True
    norm = float(np.linalg.norm(X))
    if norm < eps:
        return np.zeros_like(G, dtype=np.float64)
    X /= (norm + eps)
    for _ in range(steps):
        A = X @ X.T
        B = b * A + c * (A @ A)
        X = a * X + B @ X
    if transposed:
        X = X.T
    return X


class MatrixFactorizationProblem:
    """Ill-conditioned low-rank matrix factorization normalized to unit Frobenius norm."""
    def __init__(self, m: int = 24, n: int = 24, r: int = 4, cond: float = 200.0, seed: int = 0):
        rng = np.random.default_rng(seed)
        Q1, _ = np.linalg.qr(rng.normal(size=(m, r)))
        Q2, _ = np.linalg.qr(rng.normal(size=(n, r)))
        svals = np.geomspace(1.0, 1.0 / cond, r)
        svals = svals / np.linalg.norm(svals)  # Equal ||M||_F = 1.0 across condition numbers
        self.M = (Q1 * svals) @ Q2.T
        self.m, self.n, self.r = m, n, r
        self.U0 = rng.normal(0.0, 0.25, size=(m, r))
        self.V0 = rng.normal(0.0, 0.25, size=(n, r))

    def loss_and_grad(self, U: np.ndarray, V: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
        R = U @ V.T - self.M
        loss = 0.5 * float(np.sum(R * R))
        return loss, R @ V, R.T @ U


def _cosine_lr(base_lr: float, step: int, max_steps: int, min_ratio: float = 0.01) -> float:
    prog = min(1.0, max(0.0, (step - 1) / max(1, max_steps - 1)))
    return base_lr * (min_ratio + 0.5 * (1.0 - min_ratio) * (1.0 + math.cos(math.pi * prog)))


def run_sgd_momentum(prob: MatrixFactorizationProblem, lr: float = 0.2, beta: float = 0.9, max_evals: int = 250):
    U, V = prob.U0.copy(), prob.V0.copy()
    mU, mV = np.zeros_like(U), np.zeros_like(V)
    hist = []
    for ev in range(1, max_evals + 1):
        loss, gU, gV = prob.loss_and_grad(U, V)
        hist.append((ev, loss))
        cur_lr = _cosine_lr(lr, ev, max_evals)
        mU = beta * mU + gU
        mV = beta * mV + gV
        U -= cur_lr * mU
        V -= cur_lr * mV
    return hist


def run_adamw(prob: MatrixFactorizationProblem, lr: float = 0.05, wd: float = 1e-4, max_evals: int = 250):
    U, V = prob.U0.copy(), prob.V0.copy()
    mU, vU = np.zeros_like(U), np.zeros_like(U)
    mV, vV = np.zeros_like(V), np.zeros_like(V)
    b1, b2, eps = 0.9, 0.999, 1e-8
    hist = []
    for t in range(1, max_evals + 1):
        loss, gU, gV = prob.loss_and_grad(U, V)
        hist.append((t, loss))
        cur_lr = _cosine_lr(lr, t, max_evals)
        mU = b1 * mU + (1 - b1) * gU
        vU = b2 * vU + (1 - b2) * (gU * gU)
        mV = b1 * mV + (1 - b1) * gV
        vV = b2 * vV + (1 - b2) * (gV * gV)
        mU_h, vU_h = mU / (1 - b1 ** t), vU / (1 - b2 ** t)
        mV_h, vV_h = mV / (1 - b1 ** t), vV / (1 - b2 ** t)
        U = U * (1.0 - cur_lr * wd) - cur_lr * mU_h / (np.sqrt(vU_h) + eps)
        V = V * (1.0 - cur_lr * wd) - cur_lr * mV_h / (np.sqrt(vV_h) + eps)
    return hist


def run_muon(prob: MatrixFactorizationProblem, lr: float = 0.04, beta: float = 0.9, max_evals: int = 250):
    """Muon with matched cosine LR decay so orthogonalized steps anneal cleanly near the minimum."""
    U, V = prob.U0.copy(), prob.V0.copy()
    mU, mV = np.zeros_like(U), np.zeros_like(V)
    hist = []
    for ev in range(1, max_evals + 1):
        loss, gU, gV = prob.loss_and_grad(U, V)
        hist.append((ev, loss))
        cur_lr = _cosine_lr(lr, ev, max_evals, min_ratio=0.002)
        mU = beta * mU + gU
        mV = beta * mV + gV
        oU = newton_schulz_orthogonalize(gU + beta * mU)
        oV = newton_schulz_orthogonalize(gV + beta * mV)
        U -= cur_lr * oU
        V -= cur_lr * oV
    return hist


def run_lbfgs(prob: MatrixFactorizationProblem, m_hist: int = 10, max_evals: int = 250):
    """Two-loop L-BFGS logging accepted iterate loss at each oracle eval, with finite curvature guard & reset."""
    U_shape, V_shape = prob.U0.shape, prob.V0.shape
    nU = prob.U0.size

    def pack(U, V): return np.concatenate([U.ravel(), V.ravel()])
    def unpack(x): return x[:nU].reshape(U_shape), x[nU:].reshape(V_shape)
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
        if float(np.linalg.norm(g)) < 1e-12:
            break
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
        if not math.isfinite(gd) or gd >= 0.0:
            s_list.clear(); y_list.clear()
            d = -g
            gd = float(np.dot(g, d))

        step = 1.0
        accepted = False
        for _ in range(12):
            if evals >= max_evals:
                break
            x_new = x + step * d
            f_new, g_new = fg(x_new)
            evals += 1
            if math.isfinite(f_new) and f_new <= f + 1e-4 * step * gd:
                accepted = True
                hist.append((evals, f_new))
                break
            hist.append((evals, f))  # Log current accepted iterate loss, not rejected probe
            step *= 0.5
        if not accepted:
            if s_list:
                s_list.clear(); y_list.clear()
                continue
            break
        s_vec = x_new - x
        y_vec = g_new - g
        sy_val = float(np.dot(s_vec, y_vec))
        if math.isfinite(sy_val) and sy_val > 1e-12:
            s_list.append(s_vec)
            y_list.append(y_vec)
            if len(s_list) > m_hist:
                s_list.pop(0); y_list.pop(0)
        x, f, g = x_new, f_new, g_new
    return hist
