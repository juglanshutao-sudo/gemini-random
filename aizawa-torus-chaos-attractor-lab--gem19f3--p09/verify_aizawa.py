#!/usr/bin/env python3
"""Numerical RK4 verification for Aizawa torus chaotic attractor."""
import json, math

def deriv(s, a=0.95, b=0.7, c=0.6, d=3.5, e=0.25, f=0.1):
    x, y, z = s
    return (
        (z - b) * x - d * y,
        d * x + (z - b) * y,
        c + a * z - (z**3) / 3.0 - (x*x + y*y) * (1.0 + e * z) + f * z * (x**3),
    )

def rk4(s, dt, **kw):
    k1 = deriv(s, **kw)
    k2 = deriv([s[i] + 0.5*dt*k1[i] for i in range(3)], **kw)
    k3 = deriv([s[i] + 0.5*dt*k2[i] for i in range(3)], **kw)
    k4 = deriv([s[i] + dt*k3[i] for i in range(3)], **kw)
    return [s[i] + dt*(k1[i] + 2*k2[i] + 2*k3[i] + k4[i])/6.0 for i in range(3)]

def main():
    s1 = [0.1, 0.0, 0.0]
    s2 = [0.1001, 0.0, 0.0]
    max_r = 0.0
    max_div = 0.0
    for _ in range(12000):
        s1 = rk4(s1, 0.01)
        s2 = rk4(s2, 0.01)
        r = math.sqrt(sum(v*v for v in s1))
        assert math.isfinite(r) and r < 10.0, f"Diverged: {r}"
        max_r = max(max_r, r)
        div = math.sqrt(sum((s1[i]-s2[i])**2 for i in range(3)))
        max_div = max(max_div, div)
    # Slider range boundedness check
    for a in (0.80, 0.95, 1.05):
        for b in (0.55, 0.70, 0.85):
            for e in (0.15, 0.25, 0.35):
                s = [0.1, 0.0, 0.0]
                for _ in range(5000):
                    s = rk4(s, 0.01, a=a, b=b, e=e)
                    r = math.sqrt(sum(v*v for v in s))
                    assert math.isfinite(r) and r < 15.0, f"Diverged at a={a}, b={b}, e={e}: r={r}"
    assert max_div > 1.0, f"Expected chaotic divergence > 1.0, got {max_div}"
    print(json.dumps({"status": "PASS", "max_radius": round(max_r, 4), "chaos_max_div": round(max_div, 4), "slider_range_bounded": True}))

if __name__ == "__main__":
    main()
