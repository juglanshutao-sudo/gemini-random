#!/usr/bin/env python3
"""RK4 verifier for Hodgkin-Huxley (1952) 4D conductance-based neuron model."""
import math

C_M = 1.0
G_NA, G_K, G_L = 120.0, 36.0, 0.3
E_NA, E_K, E_L = 50.0, -77.0, -54.387

def _safe_expm1_div(x):
    return 1.0 if abs(x) < 1e-7 else x / math.expm1(x)

def rates(V):
    am = 0.1 * (V + 40.0) / (1.0 - math.exp(-(V + 40.0) / 10.0)) if abs(V + 40.0) > 1e-6 else 1.0
    bm = 4.0 * math.exp(-(V + 65.0) / 18.0)
    ah = 0.07 * math.exp(-(V + 65.0) / 20.0)
    bh = 1.0 / (1.0 + math.exp(-(V + 35.0) / 10.0))
    an = 0.01 * (V + 55.0) / (1.0 - math.exp(-(V + 55.0) / 10.0)) if abs(V + 55.0) > 1e-6 else 0.1
    bn = 0.125 * math.exp(-(V + 65.0) / 80.0)
    return am, bm, ah, bh, an, bn

def deriv(s, I_ext):
    V, m, h, n = s
    am, bm, ah, bh, an, bn = rates(V)
    I_Na = G_NA * (m ** 3) * h * (V - E_NA)
    I_K = G_K * (n ** 4) * (V - E_K)
    I_L = G_L * (V - E_L)
    return (
        (I_ext - I_Na - I_K - I_L) / C_M,
        am * (1.0 - m) - bm * m,
        ah * (1.0 - h) - bh * h,
        an * (1.0 - n) - bn * n,
    )

def simulate(I_ext, T=80.0, dt=0.02):
    V0 = -65.0
    am, bm, ah, bh, an, bn = rates(V0)
    s = (V0, am / (am + bm), ah / (ah + bh), an / (an + bn))
    spikes = 0
    prev_V = V0
    peak_V = V0
    for _ in range(int(T / dt)):
        k1 = deriv(s, I_ext)
        k2 = deriv(tuple(s[i] + 0.5*dt*k1[i] for i in range(4)), I_ext)
        k3 = deriv(tuple(s[i] + 0.5*dt*k2[i] for i in range(4)), I_ext)
        k4 = deriv(tuple(s[i] + dt*k3[i] for i in range(4)), I_ext)
        s = tuple(s[i] + (dt/6.0)*(k1[i]+2*k2[i]+2*k3[i]+k4[i]) for i in range(4))
        V = s[0]
        peak_V = max(peak_V, V)
        if prev_V < 0.0 <= V:
            spikes += 1
        prev_V = V
    return spikes, peak_V

if __name__ == "__main__":
    s0, p0 = simulate(2.0)   # sub-threshold
    s1, p1 = simulate(10.0)  # repetitive firing
    s2, p2 = simulate(20.0)  # faster firing
    assert s0 == 0 and s1 >= 4 and s2 > s1, f"Unexpected HH firing: {s0}, {s1}, {s2}"
    print(f"I=2.0 uA/cm2: spikes={s0}, peakV={p0:.2f} mV (subthreshold)")
    print(f"I=10.0 uA/cm2: spikes={s1}, peakV={p1:.2f} mV (limit cycle)")
    print(f"I=20.0 uA/cm2: spikes={s2}, peakV={p2:.2f} mV (high-freq firing)")
