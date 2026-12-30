import numpy as np

def f(s, a):
    return np.array([s[1], s[2], -a*s[2] - s[1] + 2.5 - np.exp(s[0])])

def rk4(s, a, dt):
    k1 = f(s, a); k2 = f(s+0.5*dt*k1, a); k3 = f(s+0.5*dt*k2, a); k4 = f(s+dt*k3, a)
    return s + (dt/6.0)*(k1 + 2*k2 + 2*k3 + k4)

a_vals = np.round(np.linspace(0.66, 0.74, 9), 2)
for a in a_vals:
    s = np.array([0.0, 0.5, 0.0])
    for _ in range(8000):
        s = rk4(s, a, 0.02)
        assert np.all(np.isfinite(s)) and np.linalg.norm(s) < 50.0, f"Diverged at a={a}"

s = np.array([0.0, 0.5, 0.0])
for _ in range(4000): s = rk4(s, 0.70, 0.02)
s1, s2 = s.copy(), s + np.array([1e-7, 0.0, 0.0])
lsum = 0.0
for _ in range(10000):
    s1 = rk4(s1, 0.70, 0.02); s2 = rk4(s2, 0.70, 0.02)
    d = np.linalg.norm(s2 - s1); lsum += np.log(d / 1e-7); s2 = s1 + (s2 - s1)*(1e-7 / d)
l1 = lsum / (10000 * 0.02)
assert l1 > 0.05
print(f"[PASS] WINDMI (1999): {len(a_vals)}/{len(a_vals)} slider values bounded; lambda1(a=0.70) = {l1:.4f} > 0")
