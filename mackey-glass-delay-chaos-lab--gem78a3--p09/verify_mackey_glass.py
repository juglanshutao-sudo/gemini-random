#!/usr/bin/env python3
"""
P09: Mackey-Glass (1977) Delay Differential Equation (DDE) Chaos & Benettin Lyapunov Verifier
dx/dt = beta * x(t - tau) / (1 + x(t - tau)^n) - gamma * x(t)
Standard parameters: beta=0.2, gamma=0.1, n=10; chaotic for tau >= 17.
"""
import math


def mg_rhs(x: float, x_tau: float, beta: float = 0.2, gamma: float = 0.1, n: int = 10) -> float:
    return beta * x_tau / (1.0 + x_tau ** n) - gamma * x


def estimate_lyapunov_dde(tau: int, dt: float = 0.1, transient: int = 1500, steps: int = 12000):
    delay_steps = int(round(tau / dt))
    # Initialize history ring buffers for base & perturbed delay states
    buf1 = [0.9 + 0.05 * math.sin(i * 0.1) for i in range(delay_steps + 1)]
    eps = 1e-7
    buf2 = list(buf1)
    buf2[-1] += eps
    idx = delay_steps

    def step_dde(buf, cur_idx):
        x = buf[cur_idx]
        x_d = buf[(cur_idx - delay_steps) % len(buf)]
        x_d_next = buf[(cur_idx - delay_steps + 1) % len(buf)]
        x_d_mid = 0.5 * (x_d + x_d_next)
        k1 = mg_rhs(x, x_d)
        k2 = mg_rhs(x + 0.5 * dt * k1, x_d_mid)
        k3 = mg_rhs(x + 0.5 * dt * k2, x_d_mid)
        k4 = mg_rhs(x + dt * k3, x_d_next)
        nxt_idx = (cur_idx + 1) % len(buf)
        buf[nxt_idx] = x + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        return nxt_idx

    for _ in range(transient):
        idx = step_dde(buf1, idx)
    # Copy settled delay state and apply small perturbation
    buf2 = list(buf1)
    buf2[idx] += eps

    lyap_sum = 0.0
    renorm_every = 20
    n_renorm = 0
    x_min, x_max = 1e9, -1e9
    for s in range(1, steps + 1):
        nxt = step_dde(buf1, idx)
        step_dde(buf2, idx)
        idx = nxt
        v = buf1[idx]
        x_min = min(x_min, v); x_max = max(x_max, v)
        if s % renorm_every == 0:
            dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(buf1, buf2)))
            if dist > 0:
                lyap_sum += math.log(dist / eps)
                scale = eps / dist
                for j in range(len(buf2)):
                    buf2[j] = buf1[j] + (buf2[j] - buf1[j]) * scale
                n_renorm += 1
    lam1 = lyap_sum / (n_renorm * renorm_every * dt)
    return lam1, x_min, x_max


if __name__ == "__main__":
    for tau in (17, 23, 30):
        lam1, xlo, xhi = estimate_lyapunov_dde(tau)
        print(f"tau={tau}: lambda1={lam1:+.5f} range=[{xlo:.4f}, {xhi:.4f}]")
        assert lam1 > 0.002 and 0.1 < xlo < xhi < 2.0, f"Unexpected MG chaos at tau={tau}"
    print("MACKEY-GLASS DDE VERIFIER PASS")
