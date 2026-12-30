import numpy as np
from scipy.optimize import fsolve

B, C = -0.01, -0.40

def deriv(s, a=0.20):
    x, y, z = s
    return np.array([a * x + y * z, B * x + C * y - x * z, -z - x * y])

def rk4_step(s, a, dt):
    k1 = deriv(s, a)
    k2 = deriv(s + 0.5 * dt * k1, a)
    k3 = deriv(s + 0.5 * dt * k2, a)
    k4 = deriv(s + dt * k3, a)
    return s + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)

guesses = [
    [0.0, 0.0, 0.0],
    [0.6, 0.4, -0.3],
    [-0.6, -0.4, -0.3],
    [0.6, -0.4, 0.3],
    [-0.6, 0.4, 0.3],
]
eqs = []
for g in guesses:
    sol = fsolve(lambda v: deriv(v, 0.20), g, xtol=1e-12)
    assert np.linalg.norm(deriv(sol, 0.20)) < 1e-11, f"Non-equilibrium: {sol}"
    if not any(np.linalg.norm(sol - e) < 1e-3 for e in eqs):
        eqs.append(sol)
assert len(eqs) == 5, f"Expected 5 equilibria, got {len(eqs)}"

a_vals = np.round(np.linspace(0.16, 0.24, 9), 2)
for a in a_vals:
    s = np.array([0.5, 0.5, 0.5])
    for _ in range(12000):
        s = rk4_step(s, a, 0.02)
        assert np.all(np.isfinite(s)) and np.linalg.norm(s) < 50.0, f"Diverged at a={a}"

dt = 0.02
s = np.array([0.5, 0.5, 0.5])
for _ in range(4000):
    s = rk4_step(s, 0.20, dt)
q_counts = np.zeros(4, dtype=int)
for _ in range(30000):
    s = rk4_step(s, 0.20, dt)
    q_counts[(2 if s[0] > 0 else 0) + (1 if s[1] > 0 else 0)] += 1
assert int(np.min(q_counts)) > 1000, f"Did not visit all 4 wings: {q_counts}"

s1 = s.copy()
s2 = s1 + np.array([1e-7, 0.0, 0.0])
lyap_sum = 0.0
n_lyap = 12000
for _ in range(n_lyap):
    s1 = rk4_step(s1, 0.20, dt)
    s2 = rk4_step(s2, 0.20, dt)
    d = np.linalg.norm(s2 - s1)
    lyap_sum += np.log(d / 1e-7)
    s2 = s1 + (s2 - s1) * (1e-7 / d)
lambda1 = lyap_sum / (n_lyap * dt)
assert lambda1 > 0.03, f"Expected positive chaos, got {lambda1}"
print(f"[PASS] Wang-Yu-Wang 4-wing: 5 equilibria verified, {len(a_vals)}/{len(a_vals)} bounded, 4-wing counts={q_counts.tolist()}, lambda1(a=0.20)={lambda1:.4f} > 0")
