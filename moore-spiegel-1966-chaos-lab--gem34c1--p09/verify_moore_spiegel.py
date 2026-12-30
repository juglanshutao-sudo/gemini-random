#!/usr/bin/env python3
"""5x5 parameter-grid boundedness & Benettin Lyapunov verifier for P09 Moore-Spiegel (1966)."""
import math

def deriv(s, T, R):
    x, y, z = s
    return [y, z, -z - (T - R + R * x * x) * y - T * x]

def rk4(s, dt, T, R):
    k1 = deriv(s, T, R)
    k2 = deriv([s[i] + 0.5 * dt * k1[i] for i in range(3)], T, R)
    k3 = deriv([s[i] + 0.5 * dt * k2[i] for i in range(3)], T, R)
    k4 = deriv([s[i] + dt * k3[i] for i in range(3)], T, R)
    return [s[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3)]

def check(T, R, dt=0.01):
    s, p, slog, n, max_r = [0.1, 0.0, 0.0], None, 0.0, 0, 0.0
    for i in range(5500):
        s = rk4(s, dt, T, R)
        rr = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        if not math.isfinite(rr) or rr > 120:
            return False, float("nan"), rr
        if i == 1499:
            p = [s[0] + 1e-6, s[1], s[2]]
        elif i >= 1500:
            p = rk4(p, dt, T, R)
            max_r = max(max_r, rr)
            d = math.sqrt(sum((p[j] - s[j])**2 for j in range(3)))
            if math.isfinite(d) and d > 1e-12:
                slog += math.log(d / 1e-6); n += 1
                p = [s[j] + (p[j] - s[j]) * (1e-6 / d) for j in range(3)]
    return True, slog / (max(1, n) * dt), max_r

ok = 0
for T in [5.6, 5.8, 6.0, 6.2, 6.4]:
    for R in [18.0, 19.0, 20.0, 21.0, 22.0]:
        b, lam, mr = check(T, R)
        if b: ok += 1
        if T == 6.0 and R == 20.0:
            print(f"Default (T=6.0, R=20.0): bounded={b}, lambda1={lam:.4f}, max_r={mr:.2f}")
assert ok == 25, f"Only {ok}/25 bounded"
print("Moore-Spiegel 5x5 grid: 25/25 VERIFIED")
