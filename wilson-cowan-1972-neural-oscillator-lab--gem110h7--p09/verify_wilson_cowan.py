#!/usr/bin/env python3
"""P09: Wilson-Cowan (1972) Excitatory-Inhibitory Neural Oscillator Verifier (Batch 110 / gem110h7)."""
import math

def sigmoid(x, a, theta):
    return 1.0 / (1.0 + math.exp(-a * (x - theta))) - 1.0 / (1.0 + math.exp(a * theta))

def deriv(E, I, P, Q=-0.2):
    # Classic Wilson & Cowan (1972) limit-cycle parameters
    wEE, wEI, wIE, wII = 16.0, 12.0, 15.0, 3.0
    aE, thE = 1.3, 4.0
    aI, thI = 2.0, 3.7
    dE = -E + (1.0 - E) * sigmoid(wEE * E - wEI * I + P, aE, thE)
    dI = -I + (1.0 - I) * sigmoid(wIE * E - wII * I + Q, aI, thI)
    return dE, dI

def rk4_step(E, I, P, dt=0.02):
    k1E, k1I = deriv(E, I, P)
    k2E, k2I = deriv(E + 0.5*dt*k1E, I + 0.5*dt*k1I, P)
    k3E, k3I = deriv(E + 0.5*dt*k2E, I + 0.5*dt*k2I, P)
    k4E, k4I = deriv(E + dt*k3E, I + dt*k3I, P)
    return E + dt*(k1E + 2*k2E + 2*k3E + k4E)/6.0, I + dt*(k1I + 2*k2I + 2*k3I + k4I)/6.0

if __name__ == "__main__":
    for P in [1.0, 1.5, 2.0]:
        E, I = 0.2, 0.1
        for _ in range(4000):  # transient
            E, I = rk4_step(E, I, P)
        Es, Is = [], []
        for _ in range(4000):
            E, I = rk4_step(E, I, P)
            Es.append(E); Is.append(I)
        ampE = max(Es) - min(Es)
        ampI = max(Is) - min(Is)
        print(f"P={P:.1f}: ampE={ampE:.5f}, ampI={ampI:.5f}, minE={min(Es):.4f}, maxE={max(Es):.4f}")
