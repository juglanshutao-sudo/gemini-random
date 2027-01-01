#!/usr/bin/env python3
"""Verify Zaslavsky (1978) dissipative map Lyapunov spectrum and sum rule lambda1+lambda2 = -Gamma."""
import math

def zaslavsky_lyapunov(eps=0.3, nu=12.6695, gamma=3.0, n_trans=2000, n_steps=30000):
    mu = (1.0 - math.exp(-gamma)) / gamma
    eg = math.exp(-gamma)
    x, y = 0.1234, 0.2345
    for _ in range(n_trans):
        c = math.cos(2.0 * math.pi * x)
        x = (x + nu * (1.0 + mu * y) + eps * nu * mu * c) % 1.0
        y = eg * (y + eps * c)
    # 2x2 QR Benettin Lyapunov spectrum
    q10, q20 = 1.0, 0.0
    q11, q21 = 0.0, 1.0
    s1 = s2 = 0.0
    max_y = 0.0
    for _ in range(n_steps):
        s = math.sin(2.0 * math.pi * x)
        c = math.cos(2.0 * math.pi * x)
        j00 = 1.0 - 2.0 * math.pi * eps * nu * mu * s
        j01 = nu * mu
        j10 = -2.0 * math.pi * eg * eps * s
        j11 = eg
        v10 = j00 * q10 + j01 * q20
        v20 = j10 * q10 + j11 * q20
        v11 = j00 * q11 + j01 * q21
        v21 = j10 * q11 + j11 * q21
        r11 = math.hypot(v10, v20)
        q10, q20 = v10 / r11, v20 / r11
        proj = q10 * v11 + q20 * v21
        w1 = v11 - proj * q10
        w2 = v21 - proj * q20
        r22 = math.hypot(w1, w2)
        q11, q21 = w1 / r22, w2 / r22
        s1 += math.log(r11)
        s2 += math.log(r22)
        x = (x + nu * (1.0 + mu * y) + eps * nu * mu * c) % 1.0
        y = eg * (y + eps * c)
        max_y = max(max_y, abs(y))
    l1, l2 = s1 / n_steps, s2 / n_steps
    return l1, l2, abs((l1 + l2) + gamma), max_y

if __name__ == "__main__":
    for eps in (0.3, 0.5, 0.8):
        l1, l2, sum_err, my = zaslavsky_lyapunov(eps=eps)
        assert l1 > 0.5, f"Expected chaos at eps={eps}, got l1={l1}"
        assert sum_err < 1e-10, f"Sum rule violated: {sum_err}"
        print(f"Zaslavsky eps={eps}: lambda1={l1:+.5f}, lambda2={l2:+.5f}, sum_err={sum_err:.2e}, max|y|={my:.4f}")
