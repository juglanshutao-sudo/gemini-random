#!/usr/bin/env python3
"""Numerical RK4 verification for Nosé-Hoover chaotic thermostat oscillator."""
import json, math

def deriv(s, a=1.0):
    x, y, z = s
    return (y, -x + y * z, a - y * y)

def rk4(s, dt, a=1.0):
    k1 = deriv(s, a)
    k2 = deriv([s[i] + 0.5*dt*k1[i] for i in range(3)], a)
    k3 = deriv([s[i] + 0.5*dt*k2[i] for i in range(3)], a)
    k4 = deriv([s[i] + dt*k3[i] for i in range(3)], a)
    return [s[i] + dt*(k1[i] + 2*k2[i] + 2*k3[i] + k4[i])/6.0 for i in range(3)]

def main():
    # Canonical Sprott chaotic sea initial condition (0.0, 5.0, 0.0) matching UI default
    s1 = [0.0, 5.0, 0.0]
    s2 = [0.0001, 5.0, 0.0]
    max_r = 0.0
    max_div = 0.0
    for _ in range(30000):
        s1 = rk4(s1, 0.02, 1.0)
        s2 = rk4(s2, 0.02, 1.0)
        r = math.sqrt(sum(v*v for v in s1))
        assert math.isfinite(r) and r < 25.0
        max_r = max(max_r, r)
        max_div = max(max_div, math.sqrt(sum((s1[i]-s2[i])**2 for i in range(3))))
    # Slider range check
    for a in (0.80, 1.00, 1.60):
        for x0 in (0.0, 1.0, 2.2):
            s = [x0, 5.0, 0.0]
            for _ in range(6000):
                s = rk4(s, 0.02, a)
                r = math.sqrt(sum(v*v for v in s))
                assert math.isfinite(r) and r < 30.0, f"Diverged at a={a}, x0={x0}: r={r}"
    assert max_div > 1.0, f"Expected chaotic divergence > 1.0, got {max_div}"
    print(json.dumps({"status": "PASS", "max_radius": round(max_r, 4), "chaos_max_div": round(max_div, 4), "slider_range_bounded": True}))

if __name__ == "__main__":
    main()
