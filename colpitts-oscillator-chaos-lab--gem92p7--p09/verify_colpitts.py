#!/usr/bin/env python3
"""
P09: Colpitts Oscillator (Kennedy 1994) Chaos Verifier (RK4 + Benettin LLE)
Dimensionless equations:
  dx/dt = (g / (Q*(1-k))) * (-exp(-y) + 1 + z)
  dy/dt = (g / (Q*k)) * z
  dz/dt = -(Q*k*(1-k)/g) * (x + y) - (1/Q) * z
Classic chaotic regime: k = 0.5, g = 4.46, Q in {1.30, 1.38, 1.45}
"""
import math

def f_colpitts(s, g, Q, k=0.5):
    x, y, z = s
    yc = max(-20.0, min(20.0, y))
    dx = (g / (Q * (1.0 - k))) * (-math.exp(-yc) + 1.0 + z)
    dy = (g / (Q * k)) * z
    dz = -(Q * k * (1.0 - k) / g) * (x + y) - (1.0 / Q) * z
    return (dx, dy, dz)

def rk4_step(s, dt, g, Q, k=0.5):
    k1 = f_colpitts(s, g, Q, k)
    k2 = f_colpitts((s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2]), g, Q, k)
    k3 = f_colpitts((s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2]), g, Q, k)
    k4 = f_colpitts((s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2]), g, Q, k)
    return (
        s[0] + (dt/6.0)*(k1[0]+2*k2[0]+2*k3[0]+k4[0]),
        s[1] + (dt/6.0)*(k1[1]+2*k2[1]+2*k3[1]+k4[1]),
        s[2] + (dt/6.0)*(k1[2]+2*k2[2]+2*k3[2]+k4[2]),
    )

def benettin_lle(g=4.46, Q=1.38, k=0.5, dt=0.01, warmup=4000, steps=15000):
    s = (0.02, 0.01, 0.01)
    for _ in range(warmup):
        s = rk4_step(s, dt, g, Q, k)
    d0 = 1e-7
    sp = (s[0] + d0, s[1], s[2])
    acc = 0.0
    max_r = 0.0
    for _ in range(steps):
        s = rk4_step(s, dt, g, Q, k)
        sp = rk4_step(sp, dt, g, Q, k)
        r = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
        if r > max_r: max_r = r
        dx, dy, dz = sp[0]-s[0], sp[1]-s[1], sp[2]-s[2]
        d = math.sqrt(dx*dx + dy*dy + dz*dz)
        if d > 0:
            acc += math.log(d / d0)
            scale = d0 / d
            sp = (s[0] + dx*scale, s[1] + dy*scale, s[2] + dz*scale)
    return acc / (steps * dt), max_r

if __name__ == "__main__":
    for Q in [1.30, 1.38, 1.45]:
        lle, mr = benettin_lle(g=4.46, Q=Q)
        print(f"COLPITTS Q={Q:.2f}: lambda1={lle:+.5f}, maxR={mr:.3f}")
        assert lle > 0.01 and mr < 150.0
