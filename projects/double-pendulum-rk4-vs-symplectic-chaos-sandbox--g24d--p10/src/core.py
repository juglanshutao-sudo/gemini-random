import math
from typing import Tuple, List

G = 9.81


def hamiltonian_energy(t1: float, t2: float, w1: float, w2: float, m1: float = 1.0, m2: float = 1.0, l1: float = 1.0, l2: float = 1.0) -> float:
    T = 0.5 * (m1 + m2) * (l1 ** 2) * (w1 ** 2) + 0.5 * m2 * (l2 ** 2) * (w2 ** 2) + m2 * l1 * l2 * w1 * w2 * math.cos(t1 - t2)
    V = -(m1 + m2) * G * l1 * math.cos(t1) - m2 * G * l2 * math.cos(t2)
    return T + V


def derivatives(state: Tuple[float, float, float, float], m1: float = 1.0, m2: float = 1.0, l1: float = 1.0, l2: float = 1.0):
    t1, t2, w1, w2 = state
    delta = t1 - t2
    sin_d = math.sin(delta)
    cos_d = math.cos(delta)
    denom1 = (m1 + m2) * l1 - m2 * l1 * cos_d * cos_d
    denom2 = (l2 / l1) * denom1
    a1 = (
        -m2 * l1 * w1 * w1 * sin_d * cos_d
        + m2 * G * math.sin(t2) * cos_d
        - m2 * l2 * w2 * w2 * sin_d
        - (m1 + m2) * G * math.sin(t1)
    ) / denom1
    a2 = (
        m2 * l2 * w2 * w2 * sin_d * cos_d
        + (m1 + m2) * (G * math.sin(t1) * cos_d + l1 * w1 * w1 * sin_d - G * math.sin(t2))
    ) / denom2
    return (w1, w2, a1, a2)


def step_rk4(state: Tuple[float, float, float, float], dt: float, m1: float = 1.0, m2: float = 1.0, l1: float = 1.0, l2: float = 1.0):
    k1 = derivatives(state, m1, m2, l1, l2)
    s2 = tuple(state[i] + 0.5 * dt * k1[i] for i in range(4))
    k2 = derivatives(s2, m1, m2, l1, l2)
    s3 = tuple(state[i] + 0.5 * dt * k2[i] for i in range(4))
    k3 = derivatives(s3, m1, m2, l1, l2)
    s4 = tuple(state[i] + dt * k3[i] for i in range(4))
    k4 = derivatives(s4, m1, m2, l1, l2)
    return tuple(state[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(4))


def canonical_momenta(t1: float, t2: float, w1: float, w2: float, m1: float = 1.0, m2: float = 1.0, l1: float = 1.0, l2: float = 1.0):
    c = math.cos(t1 - t2)
    p1 = (m1 + m2) * l1 * l1 * w1 + m2 * l1 * l2 * w2 * c
    p2 = m2 * l2 * l2 * w2 + m2 * l1 * l2 * w1 * c
    return p1, p2


def velocities_from_momenta(t1: float, t2: float, p1: float, p2: float, m1: float = 1.0, m2: float = 1.0, l1: float = 1.0, l2: float = 1.0):
    c = math.cos(t1 - t2)
    s = math.sin(t1 - t2)
    det = l1 * l2 * (m1 + m2 * s * s)
    w1 = (l2 * p1 - l1 * p2 * c) / (l1 * det)
    w2 = (l1 * (m1 + m2) * p2 - l2 * m2 * p1 * c) / (l2 * m2 * det)
    return w1, w2


def step_symplectic_midpoint(state: Tuple[float, float, float, float], dt: float, m1: float = 1.0, m2: float = 1.0, l1: float = 1.0, l2: float = 1.0):
    # 2nd-order Velocity-Verlet / Stormer-Verlet style canonical symplectic step (fixed-point implicit midpoint in (q, p))
    t1, t2, w1, w2 = state
    p1, p2 = canonical_momenta(t1, t2, w1, w2, m1, m2, l1, l2)

    def h_grad(q1, q2, P1, P2):
        dq = q1 - q2
        c = math.cos(dq)
        s = math.sin(dq)
        denom = m1 + m2 * s * s
        # dq/dt = dH/dp
        dq1 = (l2 * P1 - l1 * P2 * c) / (l1 * l1 * l2 * denom)
        dq2 = (l1 * (m1 + m2) * P2 - l2 * m2 * P1 * c) / (l1 * l2 * l2 * m2 * denom)
        # dp/dt = -dH/dq
        c1 = (P1 * P2 * s) / (l1 * l2 * denom)
        c2 = (
            (l2 * l2 * m2 * P1 * P1 + l1 * l1 * (m1 + m2) * P2 * P2 - 2.0 * l1 * l2 * m2 * P1 * P2 * c)
            * s * c
        ) / (l1 * l1 * l2 * l2 * denom * denom)
        dp1 = -(m1 + m2) * G * l1 * math.sin(q1) - c1 + c2
        dp2 = -m2 * G * l2 * math.sin(q2) + c1 - c2
        return dq1, dq2, dp1, dp2

    # 4 fixed-point iterations for implicit midpoint (exact symplectic 2nd-order for non-separable H)
    mq1, mq2, mP1, mP2 = t1, t2, p1, p2
    for _ in range(16):
        dq1, dq2, dp1, dp2 = h_grad(mq1, mq2, mP1, mP2)
        nq1, nq2 = t1 + 0.5 * dt * dq1, t2 + 0.5 * dt * dq2
        nP1, nP2 = p1 + 0.5 * dt * dp1, p2 + 0.5 * dt * dp2
        err = max(abs(nq1 - mq1), abs(nq2 - mq2), abs(nP1 - mP1), abs(nP2 - mP2))
        mq1, mq2, mP1, mP2 = nq1, nq2, nP1, nP2
        if err < 1e-12:
            break
    dq1, dq2, dp1, dp2 = h_grad(mq1, mq2, mP1, mP2)
    nt1, nt2 = t1 + dt * dq1, t2 + dt * dq2
    np1, np2 = p1 + dt * dp1, p2 + dt * dp2
    nw1, nw2 = velocities_from_momenta(nt1, nt2, np1, np2, m1, m2, l1, l2)
    return (nt1, nt2, nw1, nw2)


def simulate_energy_drift(state0: Tuple[float, float, float, float], dt: float = 0.01, steps: int = 1000):
    e0 = hamiltonian_energy(*state0)
    s_rk = state0
    s_sym = state0
    max_rk = 0.0
    max_sym = 0.0
    for _ in range(steps):
        s_rk = step_rk4(s_rk, dt)
        s_sym = step_symplectic_midpoint(s_sym, dt)
        max_rk = max(max_rk, abs(hamiltonian_energy(*s_rk) - e0))
        max_sym = max(max_sym, abs(hamiltonian_energy(*s_sym) - e0))
    return {"e0": e0, "rk4_max_drift": max_rk, "symplectic_max_drift": max_sym}
