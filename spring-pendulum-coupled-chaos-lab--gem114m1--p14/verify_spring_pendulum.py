#!/usr/bin/env python3
"""Verify 2D Elastic Spring-Pendulum Hamiltonian energy conservation & Benettin maximal Lyapunov exponent."""
import math

# m=1, g=9.81, L0=1.0, k=29.43=3*m*g/L0 => L_eq = L0 + m*g/k = 4/3, exact 2:1 autoresonance: omega_r/omega_theta = sqrt((k/m)/(g/L_eq)) = 2.00000
G = 9.81
L0 = 1.0
K_SPR = 29.43

def energy(r, th, vr, vth):
    return 0.5 * (vr*vr + (r*vth)**2) + 0.5 * K_SPR * (r - L0)**2 - G * r * math.cos(th)

def deriv(s):
    r, th, vr, vth = s
    ar = r * vth * vth + G * math.cos(th) - K_SPR * (r - L0)
    ath = (-2.0 * vr * vth - G * math.sin(th)) / r
    return (vr, vth, ar, ath)

def rk4_step(s, dt):
    k1 = deriv(s)
    k2 = deriv(tuple(s[i] + 0.5*dt*k1[i] for i in range(4)))
    k3 = deriv(tuple(s[i] + 0.5*dt*k2[i] for i in range(4)))
    k4 = deriv(tuple(s[i] + dt*k3[i] for i in range(4)))
    return tuple(s[i] + (dt/6.0)*(k1[i] + 2*k2[i] + 2*k3[i] + k4[i]) for i in range(4))

def lyapunov_and_energy(s0, dt=0.004, steps=15000):
    s = s0
    e0 = energy(*s)
    max_de = 0.0
    eps = 1e-7
    p = (s[0] + eps, s[1], s[2], s[3])
    lyap_sum = 0.0
    renorm = 25
    count = 0
    for step in range(1, steps + 1):
        s = rk4_step(s, dt)
        p = rk4_step(p, dt)
        de = abs(energy(*s) - e0)
        if de > max_de:
            max_de = de
        if step % renorm == 0:
            diff = [p[i] - s[i] for i in range(4)]
            dist = math.sqrt(sum(d*d for d in diff))
            if step > 2000:
                lyap_sum += math.log(dist / eps)
                count += 1
            p = tuple(s[i] + eps * diff[i] / dist for i in range(4))
    lam1 = lyap_sum / (count * renorm * dt)
    return e0, max_de, lam1

if __name__ == "__main__":
    cases = [
        ("low_energy_regular", (1.28, 0.15, 0.0, 0.0)),
        ("med_energy_chaos",   (1.55, 1.35, 0.0, 0.0)),
        ("high_energy_chaos",  (1.75, 2.20, 0.0, 0.0)),
    ]
    for name, s0 in cases:
        e0, max_de, lam1 = lyapunov_and_energy(s0)
        print(f"{name}: E0={e0:.4f}, max|dE|={max_de:.2e}, lambda1={lam1:+.5f}")
        assert max_de < 1e-5, f"Energy drift too large: {max_de}"
    print("SPRING PENDULUM VERIFY PASS")
