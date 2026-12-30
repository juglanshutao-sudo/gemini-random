import numpy as np

def f(s, I):
    return np.array([s[1] - s[0]**3 + 3*s[0]**2 - s[2] + I, 1.0 - 5*s[0]**2 - s[1], 0.006*(4.0*(s[0] + 1.6) - s[2])])

def rk4(s, I, dt):
    k1 = f(s, I); k2 = f(s+0.5*dt*k1, I); k3 = f(s+0.5*dt*k2, I); k4 = f(s+dt*k3, I)
    return s + (dt/6.0)*(k1 + 2*k2 + 2*k3 + k4)

I_vals = np.round(np.linspace(3.18, 3.30, 7), 2)
for I in I_vals:
    s = np.array([0.0, 0.0, 3.0])
    for _ in range(8000):
        s = rk4(s, I, 0.05)
        assert np.all(np.isfinite(s)) and np.linalg.norm(s) < 30.0, f"Diverged at I={I}"

s = np.array([0.0, 0.0, 3.0])
for _ in range(5000): s = rk4(s, 3.25, 0.05)
s1, s2 = s.copy(), s + np.array([1e-7, 0.0, 0.0])
lsum = 0.0
for _ in range(12000):
    s1 = rk4(s1, 3.25, 0.05); s2 = rk4(s2, 3.25, 0.05)
    d = np.linalg.norm(s2 - s1); lsum += np.log(d / 1e-7); s2 = s1 + (s2 - s1)*(1e-7 / d)
l1 = lsum / (12000 * 0.05)
assert l1 > 0.003
print(f"[PASS] Hindmarsh-Rose (1984): {len(I_vals)}/{len(I_vals)} slider values bounded; lambda1(I=3.25) = {l1:.4f} > 0")
