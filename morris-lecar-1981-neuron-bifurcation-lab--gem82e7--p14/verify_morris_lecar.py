#!/usr/bin/env python3
"""RK4 verifier for Morris-Lecar (1981) Type-I/Type-II neuron excitability & limit cycle."""
import math

C = 20.0
gCa, gK, gL = 4.4, 8.0, 2.0
VCa, VK, VL = 120.0, -84.0, -60.0
V1, V2, V3, V4, phi = -1.2, 18.0, 2.0, 30.0, 0.04


def deriv(V, w, I_ext):
    m_inf = 0.5 * (1.0 + math.tanh((V - V1) / V2))
    w_inf = 0.5 * (1.0 + math.tanh((V - V3) / V4))
    tau_w = 1.0 / math.cosh((V - V3) / (2.0 * V4))
    dV = (I_ext - gCa * m_inf * (V - VCa) - gK * w * (V - VK) - gL * (V - VL)) / C
    dw = phi * (w_inf - w) / tau_w
    return dV, dw


def simulate(I_ext, dt=0.1, steps=6000):
    V, w = -50.0, 0.02
    vs = []
    for _ in range(steps):
        k1 = deriv(V, w, I_ext)
        k2 = deriv(V + 0.5 * dt * k1[0], w + 0.5 * dt * k1[1], I_ext)
        k3 = deriv(V + 0.5 * dt * k2[0], w + 0.5 * dt * k2[1], I_ext)
        k4 = deriv(V + dt * k3[0], w + dt * k3[1], I_ext)
        V += (dt / 6.0) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        w += (dt / 6.0) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        vs.append(V)
    tail = vs[steps // 2:]
    amp = max(tail) - min(tail)
    spikes = sum(1 for i in range(1, len(tail)) if tail[i - 1] < 0.0 <= tail[i])
    freq_hz = spikes / ((len(tail) * dt) / 1000.0)
    return amp, spikes, freq_hz


if __name__ == "__main__":
    for I in (30.0, 95.0, 150.0):
        amp, spk, hz = simulate(I)
        print(f"MORRIS-LECAR I={I:5.1f}: amp={amp:6.2f} mV, spikes={spk}, freq={hz:5.2f} Hz")
