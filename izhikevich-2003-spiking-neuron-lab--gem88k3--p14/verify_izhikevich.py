#!/usr/bin/env python3
"""Verifier for Izhikevich (2003) Spiking Neuron Model across 4 cortical regimes."""

PRESETS = {
    "RS": (0.02, 0.2, -65.0, 8.0, 10.0),   # Regular Spiking
    "IB": (0.02, 0.2, -55.0, 4.0, 10.0),   # Intrinsically Bursting
    "CH": (0.02, 0.2, -50.0, 2.0, 10.0),   # Chattering
    "FS": (0.10, 0.2, -65.0, 2.0, 10.0),   # Fast Spiking
}

def simulate(a, b, c, d, I_ext, T=300.0, dt=0.25):
    v, u = -65.0, b * (-65.0)
    spikes = []
    steps = int(T / dt)
    for k in range(steps):
        # Two half-steps for numerical stability per Izhikevich (2003)
        for _ in range(2):
            v += 0.5 * dt * (0.04 * v * v + 5.0 * v + 140.0 - u + I_ext)
        u += dt * a * (b * v - u)
        if v >= 30.0:
            spikes.append(round(k * dt, 3))
            v = c
            u += d
    isis = [round(b_ - a_, 3) for a_, b_ in zip(spikes, spikes[1:])]
    return len(spikes), isis

if __name__ == "__main__":
    counts = {}
    for name, params in PRESETS.items():
        n_sp, isis = simulate(*params)
        counts[name] = n_sp
        print(f"{name}: spikes={n_sp}, mean_ISI={sum(isis)/len(isis):.2f}ms, min_ISI={min(isis):.2f}ms, max_ISI={max(isis):.2f}ms")
    assert counts["FS"] > counts["RS"] and counts["CH"] > counts["RS"]
    print("IZHIKEVICH VERIFY PASS")
