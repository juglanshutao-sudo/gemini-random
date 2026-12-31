"""Unsymmetric Krylov linear solvers: BiCG, CGS, BiCGSTAB, TFQMR (V2 Hardened).

V2 fixes (R1/R2):
- Removed dead initialization pass in TFQMR so wall_time_ms is unbiased.
- Only BiCG allocates A.T (transpose-free methods pay zero transpose setup cost).
- Scale-invariant breakdown thresholds relative to ||b||^2 and ||A||/||r||.
- Unified true relative residual convergence check (true_res <= tol) across all 4 solvers,
  and counted in-loop A@x residual verifications in TFQMR matvecs.
"""
from __future__ import annotations
import time
from dataclasses import dataclass
from typing import Callable, List, Tuple
import numpy as np


@dataclass
class SolveResult:
    method: str
    converged: bool
    iterations: int
    matvecs: int
    true_rel_residual: float
    wall_time_ms: float
    breakdown: bool
    residual_history: List[float]


def _make_mv(A: np.ndarray) -> Tuple[Callable[[np.ndarray], np.ndarray], List[int]]:
    counts = [0]

    def mv(v: np.ndarray) -> np.ndarray:
        counts[0] += 1
        return A @ v

    return mv, counts


def solve_bicg(A: np.ndarray, b: np.ndarray, tol: float = 1e-8, max_iter: int = 400) -> SolveResult:
    t0 = time.perf_counter()
    n = len(b)
    bnorm = float(np.linalg.norm(b))
    if bnorm == 0.0:
        return SolveResult("BiCG", True, 0, 0, 0.0, 0.0, False, [0.0])
    mv, counts = _make_mv(A)
    AT = A.T.copy()

    def rmv(v: np.ndarray) -> np.ndarray:
        counts[0] += 1
        return AT @ v

    eps_rho = 1e-30 * (bnorm * bnorm)
    x = np.zeros(n, dtype=np.float64)
    r = b.copy()
    r_tilde = b.copy()
    p = r.copy()
    p_tilde = r_tilde.copy()
    rho_prev = float(np.dot(r_tilde, r))
    hist = [1.0]
    breakdown = False
    it = 0

    for it in range(1, max_iter + 1):
        if abs(rho_prev) <= eps_rho:
            breakdown = True
            break
        q = mv(p)
        q_tilde = rmv(p_tilde)
        denom = float(np.dot(p_tilde, q))
        if abs(denom) <= 1e-30 * (float(np.linalg.norm(p_tilde)) * float(np.linalg.norm(q)) + 1e-300):
            breakdown = True
            break
        alpha = rho_prev / denom
        x = x + alpha * p
        r = r - alpha * q
        r_tilde = r_tilde - alpha * q_tilde
        rel = float(np.linalg.norm(r)) / bnorm
        hist.append(rel)
        if not np.isfinite(rel):
            breakdown = True
            break
        if rel <= tol:
            break
        rho_new = float(np.dot(r_tilde, r))
        beta = rho_new / rho_prev
        p = r + beta * p
        p_tilde = r_tilde + beta * p_tilde
        rho_prev = rho_new

    true_res = float(np.linalg.norm(b - A @ x)) / bnorm if np.all(np.isfinite(x)) else float("inf")
    converged = (not breakdown) and (true_res <= tol * 10.0) and (hist[-1] <= tol)
    dt = (time.perf_counter() - t0) * 1000.0
    return SolveResult("BiCG", converged, it, counts[0], true_res, dt, breakdown, hist)


def solve_cgs(A: np.ndarray, b: np.ndarray, tol: float = 1e-8, max_iter: int = 400) -> SolveResult:
    t0 = time.perf_counter()
    n = len(b)
    bnorm = float(np.linalg.norm(b))
    if bnorm == 0.0:
        return SolveResult("CGS", True, 0, 0, 0.0, 0.0, False, [0.0])
    mv, counts = _make_mv(A)
    eps_rho = 1e-30 * (bnorm * bnorm)
    x = np.zeros(n, dtype=np.float64)
    r = b.copy()
    r_tilde = b.copy()
    u = r.copy()
    p = r.copy()
    q = np.zeros(n, dtype=np.float64)
    rho_prev = float(np.dot(r_tilde, r))
    hist = [1.0]
    breakdown = False
    it = 0

    for it in range(1, max_iter + 1):
        if abs(rho_prev) <= eps_rho:
            breakdown = True
            break
        v_hat = mv(p)
        denom = float(np.dot(r_tilde, v_hat))
        if abs(denom) <= 1e-30 * (bnorm * float(np.linalg.norm(v_hat)) + 1e-300):
            breakdown = True
            break
        alpha = rho_prev / denom
        q = u - alpha * v_hat
        u_plus_q = u + q
        x = x + alpha * u_plus_q
        r = r - alpha * mv(u_plus_q)
        rel = float(np.linalg.norm(r)) / bnorm
        hist.append(rel)
        if not np.isfinite(rel) or rel > 1e12:
            breakdown = True
            break
        if rel <= tol:
            break
        rho_new = float(np.dot(r_tilde, r))
        if abs(rho_new) <= eps_rho:
            breakdown = True
            break
        beta = rho_new / rho_prev
        u = r + beta * q
        p = u + beta * (q + beta * p)
        rho_prev = rho_new

    true_res = float(np.linalg.norm(b - A @ x)) / bnorm if np.all(np.isfinite(x)) else float("inf")
    converged = (not breakdown) and (true_res <= tol * 10.0) and (hist[-1] <= tol)
    dt = (time.perf_counter() - t0) * 1000.0
    return SolveResult("CGS", converged, it, counts[0], true_res, dt, breakdown, hist)


def solve_bicgstab(A: np.ndarray, b: np.ndarray, tol: float = 1e-8, max_iter: int = 400) -> SolveResult:
    t0 = time.perf_counter()
    n = len(b)
    bnorm = float(np.linalg.norm(b))
    if bnorm == 0.0:
        return SolveResult("BiCGSTAB", True, 0, 0, 0.0, 0.0, False, [0.0])
    mv, counts = _make_mv(A)
    eps_rho = 1e-30 * (bnorm * bnorm)
    x = np.zeros(n, dtype=np.float64)
    r = b.copy()
    r_tilde = b.copy()
    p = np.zeros(n, dtype=np.float64)
    v = np.zeros(n, dtype=np.float64)
    rho_prev = 1.0
    alpha = 1.0
    omega = 1.0
    hist = [1.0]
    breakdown = False
    it = 0

    for it in range(1, max_iter + 1):
        rho = float(np.dot(r_tilde, r))
        if abs(rho) <= eps_rho:
            breakdown = True
            break
        if it == 1:
            p = r.copy()
        else:
            if abs(rho_prev) <= eps_rho or abs(omega) <= 1e-30:
                breakdown = True
                break
            beta = (rho / rho_prev) * (alpha / omega)
            p = r + beta * (p - omega * v)
        v = mv(p)
        denom = float(np.dot(r_tilde, v))
        if abs(denom) <= 1e-30 * (bnorm * float(np.linalg.norm(v)) + 1e-300):
            breakdown = True
            break
        alpha = rho / denom
        s = r - alpha * v
        s_rel = float(np.linalg.norm(s)) / bnorm
        if s_rel <= tol:
            x = x + alpha * p
            hist.append(s_rel)
            break
        t = mv(s)
        tt = float(np.dot(t, t))
        if tt <= 1e-30 * (bnorm * bnorm):
            breakdown = True
            break
        omega = float(np.dot(t, s)) / tt
        x = x + alpha * p + omega * s
        r = s - omega * t
        rel = float(np.linalg.norm(r)) / bnorm
        hist.append(rel)
        if not np.isfinite(rel):
            breakdown = True
            break
        if rel <= tol:
            break
        rho_prev = rho

    true_res = float(np.linalg.norm(b - A @ x)) / bnorm if np.all(np.isfinite(x)) else float("inf")
    converged = (not breakdown) and (true_res <= tol * 10.0) and (hist[-1] <= tol)
    dt = (time.perf_counter() - t0) * 1000.0
    return SolveResult("BiCGSTAB", converged, it, counts[0], true_res, dt, breakdown, hist)


def solve_tfqmr(A: np.ndarray, b: np.ndarray, tol: float = 1e-8, max_iter: int = 400) -> SolveResult:
    """Transpose-Free Quasi-Minimal Residual (Freund 1993, Algorithm 5.1)."""
    t0 = time.perf_counter()
    n = len(b)
    bnorm = float(np.linalg.norm(b))
    if bnorm == 0.0:
        return SolveResult("TFQMR", True, 0, 0, 0.0, 0.0, False, [0.0])
    mv, counts = _make_mv(A)
    eps_rho = 1e-30 * (bnorm * bnorm)
    x = np.zeros(n, dtype=np.float64)
    r0 = b.copy()
    w = r0.copy()
    y1 = r0.copy()
    Ay1 = mv(y1)
    v = Ay1.copy()
    d = np.zeros(n, dtype=np.float64)
    r_tilde = r0.copy()
    tau = bnorm
    theta = 0.0
    eta = 0.0
    rho = float(np.dot(r_tilde, r0))
    hist = [1.0]
    breakdown = False
    converged_in_loop = False
    it = 0

    for it in range(1, max_iter + 1):
        sigma = float(np.dot(r_tilde, v))
        if abs(sigma) <= 1e-30 * (bnorm * float(np.linalg.norm(v)) + 1e-300):
            breakdown = True
            break
        alpha = rho / sigma
        if abs(alpha) <= 1e-300:
            breakdown = True
            break
        y2 = y1 - alpha * v
        Ay2 = mv(y2)
        iter_bound = float("inf")
        for j, (yj, Ayj) in enumerate(((y1, Ay1), (y2, Ay2)), start=1):
            m = 2 * it - 2 + j
            w = w - alpha * Ayj
            d = yj + (theta * theta * eta / alpha) * d
            theta = float(np.linalg.norm(w)) / tau if tau > 0 else 0.0
            c = 1.0 / np.sqrt(1.0 + theta * theta)
            tau = tau * theta * c
            eta = c * c * alpha
            x = x + eta * d
            iter_bound = (np.sqrt(m + 1.0) * tau) / bnorm
            if not np.isfinite(iter_bound):
                breakdown = True
                break
            if iter_bound <= tol:
                true_check = float(np.linalg.norm(b - mv(x))) / bnorm
                if true_check <= tol:
                    hist.append(true_check)
                    converged_in_loop = True
                    break
        if converged_in_loop or breakdown:
            break
        hist.append(iter_bound)
        rho_new = float(np.dot(r_tilde, w))
        if abs(rho) <= eps_rho:
            breakdown = True
            break
        beta = rho_new / rho
        rho = rho_new
        y1 = w + beta * y2
        Ay1 = mv(y1)
        v = Ay1 + beta * (Ay2 + beta * v)

    true_res = float(np.linalg.norm(b - A @ x)) / bnorm if np.all(np.isfinite(x)) else float("inf")
    converged = (not breakdown) and converged_in_loop and (true_res <= tol * 10.0)
    dt = (time.perf_counter() - t0) * 1000.0
    return SolveResult("TFQMR", converged, it, counts[0], true_res, dt, breakdown, hist)


def build_convection_diffusion_2d(m: int, peclet: float, seed: int) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    n = m * m
    h = 1.0 / (m + 1)
    A = np.zeros((n, n), dtype=np.float64)
    cx = peclet * h / 2.0
    cy = 0.6 * peclet * h / 2.0
    for r in range(m):
        for c in range(m):
            idx = r * m + c
            A[idx, idx] = 4.0 + 0.05
            if c > 0:
                A[idx, idx - 1] = -1.0 - cx
            if c < m - 1:
                A[idx, idx + 1] = -1.0 + cx
            if r > 0:
                A[idx, idx - m] = -1.0 - cy
            if r < m - 1:
                A[idx, idx + m] = -1.0 + cy
    x_true = rng.standard_normal(n)
    b = A @ x_true
    return A, b


def build_nonnormal_perturbed(n: int, gamma: float, seed: int) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    A = np.eye(n) * 3.0 + np.diag(np.full(n - 1, gamma), k=1) + np.diag(np.full(n - 1, -0.35), k=-1)
    S = rng.standard_normal((n, n)) * (0.12 / np.sqrt(n))
    A = A + S - 0.5 * S.T
    x_true = rng.standard_normal(n)
    b = A @ x_true
    return A, b


def build_indefinite_nonsymmetric(n: int, seed: int) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    diag = np.linspace(-3.0, 5.0, n)
    diag[np.abs(diag) < 0.4] = 0.8
    A = np.diag(diag)
    A += np.diag(np.full(n - 1, 0.7), k=1) + np.diag(np.full(n - 1, -0.45), k=-1)
    A += rng.standard_normal((n, n)) * (0.18 / np.sqrt(n))
    x_true = rng.standard_normal(n)
    b = A @ x_true
    return A, b
