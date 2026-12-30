import numpy as np

def f(s, B=102.0, C=3.0, p=0.0):
    x, y, z = s
    return np.array([B*y - C*(x + p), x*z - y, -x*y - z + 1.0])

def rk4_step(s, dt, B=102.0, C=3.0, p=0.0):
    k1 = f(s, B, C, p)
    k2 = f(s + 0.5*dt*k1, B, C, p)
    k3 = f(s + 0.5*dt*k2, B, C, p)
    k4 = f(s + dt*k3, B, C, p)
    return s + (dt/6.0)*(k1 + 2*k2 + 2*k3 + k4)

if __name__ == "__main__":
    presets = [(102.0, 3.0, 0.0), (110.0, 3.0, 0.0), (120.0, 3.0, 0.5), (95.0, 2.8, 0.0), (105.0, 3.2, -0.3)]
    bounded = 0
    for B, C, p in presets:
        s = np.array([0.5, 0.5, 0.5])
        ok = True
        for _ in range(8000):
            s = rk4_step(s, 0.002, B, C, p)
            if not np.all(np.isfinite(s)) or np.linalg.norm(s) > 1e3:
                ok = False
                break
        if ok:
            bounded += 1
    # Benettin Lyapunov for canonical B=102, C=3, p=0
    s1 = np.array([0.5, 0.5, 0.5])
    for _ in range(3000):
        s1 = rk4_step(s1, 0.002)
    eps = 1e-7
    s2 = s1 + np.array([eps, 0.0, 0.0])
    lyap_sum, steps, dt = 0.0, 12000, 0.002
    for _ in range(steps):
        s1 = rk4_step(s1, dt)
        s2 = rk4_step(s2, dt)
        d = np.linalg.norm(s2 - s1)
        lyap_sum += np.log(d / eps)
        s2 = s1 + (s2 - s1) * (eps / d)
    lam1 = lyap_sum / (steps * dt)
    print(f"Vallis 1986: bounded={bounded}/{len(presets)}, lambda_1={lam1:.4f}")
    assert bounded == len(presets) and lam1 > 0.2
