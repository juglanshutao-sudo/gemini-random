#!/usr/bin/env python3
import math

def rk4_step(s, a, dt):
    def f(v):
        x, y, z = v
        return (-y + z * z, x + a * y, x - z)
    k1 = f(s)
    k2 = f((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]))
    k3 = f((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]))
    k4 = f((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]))
    return (
        s[0] + dt*(k1[0]+2*k2[0]+2*k3[0]+k4[0])/6.0,
        s[1] + dt*(k1[1]+2*k2[1]+2*k3[1]+k4[1])/6.0,
        s[2] + dt*(k1[2]+2*k2[2]+2*k3[2]+k4[2])/6.0,
    )

def run_sim(a=0.5, x0=0.1, y0=0.1, z0=0.1, dt=0.02, warmup=500, steps=5000):
    s = (x0, y0, z0)
    eps = 1e-7
    sp = (x0 + eps, y0, z0)
    max_r = 0.0
    lyap_sum = 0.0
    for i in range(warmup + steps):
        s = rk4_step(s, a, dt)
        sp = rk4_step(sp, a, dt)
        r = math.sqrt(s[0]*s[0] + s[1]*s[1] + s[2]*s[2])
        if not math.isfinite(r) or r > 1e3:
            return False, 0.0, r
        if i >= warmup:
            if r > max_r:
                max_r = r
            d = math.sqrt((sp[0]-s[0])**2 + (sp[1]-s[1])**2 + (sp[2]-s[2])**2)
            if d > 0:
                lyap_sum += math.log(d / eps)
                sp = (s[0] + eps*(sp[0]-s[0])/d, s[1] + eps*(sp[1]-s[1])/d, s[2] + eps*(sp[2]-s[2])/d)
    return True, lyap_sum / (steps * dt), max_r

def main():
    ok, lam, mr = run_sim(0.5)
    assert ok and lam > 0.05 and mr < 20.0
    print(f"Default (a=0.5): bounded={ok}, lambda1={lam:.4f}, max_r={mr:.2f}")
    passed = 0
    for a in (0.46, 0.475, 0.49, 0.505, 0.52):
        for x0 in (0.05, 0.10, 0.15, 0.20, 0.25):
            ok_g, _, _ = run_sim(a=a, x0=x0, warmup=500, steps=1500)
            if ok_g:
                passed += 1
    assert passed == 25, f"Expected 25/25 bounded, got {passed}"
    print(f"Grid check: {passed}/25 VERIFIED")

if __name__ == "__main__":
    main()
