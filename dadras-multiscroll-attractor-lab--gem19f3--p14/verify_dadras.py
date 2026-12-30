#!/usr/bin/env python3
"""Numerical RK4 verification for Dadras multi-scroll chaotic attractor."""
import json, math

def deriv(s, a=3.0, b=2.7, c=1.7, d=2.0, e=9.0):
    x, y, z = s
    return (y - a*x + b*y*z, c*y - x*z + z, d*x*y - e*z)

def rk4(s, dt, **kw):
    k1 = deriv(s, **kw)
    k2 = deriv([s[i] + 0.5*dt*k1[i] for i in range(3)], **kw)
    k3 = deriv([s[i] + 0.5*dt*k2[i] for i in range(3)], **kw)
    k4 = deriv([s[i] + dt*k3[i] for i in range(3)], **kw)
    return [s[i] + dt*(k1[i] + 2*k2[i] + 2*k3[i] + k4[i])/6.0 for i in range(3)]

def main():
    s1 = [1.1, 2.1, -2.0]
    s2 = [1.1001, 2.1, -2.0]
    max_r = 0.0
    max_div = 0.0
    for _ in range(10000):
        s1 = rk4(s1, 0.008)
        s2 = rk4(s2, 0.008)
        r = math.sqrt(sum(v*v for v in s1))
        assert math.isfinite(r) and r < 50.0, f"Diverged: {r}"
        max_r = max(max_r, r)
        div = math.sqrt(sum((s1[i]-s2[i])**2 for i in range(3)))
        max_div = max(max_div, div)
    # Slider bounds check
    for a in (2.4, 3.0, 3.6):
        for b in (2.2, 2.7, 3.2):
            for c in (1.3, 1.7, 2.1):
                s = [1.1, 2.1, -2.0]
                for _ in range(4000):
                    s = rk4(s, 0.008, a=a, b=b, c=c)
                    r = math.sqrt(sum(v*v for v in s))
                    assert math.isfinite(r) and r < 60.0, f"Diverged at a={a}, b={b}, c={c}: r={r}"
    assert max_div > 5.0, f"Expected chaotic divergence > 5.0, got {max_div}"
    print(json.dumps({"status": "PASS", "max_radius": round(max_r, 4), "chaos_max_div": round(max_div, 4), "slider_range_bounded": True}))

if __name__ == "__main__":
    main()
