#!/usr/bin/env python3
"""5x5 parameter-grid boundedness & Benettin Lyapunov verifier for P14 Rikitake (1958) dynamo."""
import math

def deriv(s, mu, a):
    x, y, z = s
    return [-mu * x + z * y, -mu * y + (z - a) * x, 1.0 - x * y]

def rk4(s, dt, mu, a):
    k1 = deriv(s, mu, a)
    k2 = deriv([s[i] + 0.5 * dt * k1[i] for i in range(3)], mu, a)
    k3 = deriv([s[i] + 0.5 * dt * k2[i] for i in range(3)], mu, a)
    k4 = deriv([s[i] + dt * k3[i] for i in range(3)], mu, a)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

def check(mu, a, dt=0.01):
    s, p, slog, n, max_r = [0.1, 0.5, 1.0], None, 0.0, 0, 0.0
    for i in range(5500):
        s = rk4(s, dt, mu, a)
        rr = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        if not math.isfinite(rr) or rr > 80:
            return False, float("nan"), rr
        if i == 1499:
            p = [s[0] + 1e-6, s[1], s[2]]
        elif i >= 1500:
            p = rk4(p, dt, mu, a)
            max_r = max(max_r, rr)
            d = math.sqrt(sum((p[j] - s[j])**2 for j in range(3)))
            if math.isfinite(d) and d > 1e-12:
                slog += math.log(d / 1e-6); n += 1
                p = [s[j] + (p[j] - s[j]) * (1e-6 / d) for j in range(3)]
    return True, slog / (max(1, n) * dt), max_r

ok = 0
for mu in [1.6, 1.8, 2.0, 2.2, 2.4]:
    for a in [4.4, 4.7, 5.0, 5.3, 5.6]:
        b, lam, mr = check(mu, a)
        if b: ok += 1
        if mu == 2.0 and a == 5.0:
            print(f"Default (mu=2.0, a=5.0): bounded={b}, lambda1={lam:.4f}, max_r={mr:.2f}")
assert ok == 25, f"Only {ok}/25 bounded"
print("Rikitake 5x5 grid: 25/25 VERIFIED")
