import numpy as np

def f(s, alpha=0.165, beta=1.0, gamma=0.201, mu=0.047):
    x, y, z = s
    return np.array([y - beta*z, -x + 2.0*gamma*y + alpha*z, (x - z**3 + z) / mu])

def rk4_step(s, dt, alpha=0.165, beta=1.0, gamma=0.201, mu=0.047):
    k1 = f(s, alpha, beta, gamma, mu)
    k2 = f(s + 0.5*dt*k1, alpha, beta, gamma, mu)
    k3 = f(s + 0.5*dt*k2, alpha, beta, gamma, mu)
    k4 = f(s + dt*k3, alpha, beta, gamma, mu)
    return s + (dt/6.0)*(k1 + 2*k2 + 2*k3 + k4)

if __name__ == "__main__":
    presets = [
        (0.165, 1.0, 0.201, 0.047),
        (0.165, 1.0, 0.220, 0.047),
        (0.165, 1.0, 0.250, 0.050),
        (0.180, 1.0, 0.210, 0.047),
        (0.150, 1.0, 0.205, 0.045),
    ]
    bounded = 0
    for params in presets:
        s = np.array([0.2, 0.1, 0.1])
        ok = True
        for _ in range(12000):
            s = rk4_step(s, 0.004, *params)
            if not np.all(np.isfinite(s)) or np.linalg.norm(s) > 100.0:
                ok = False
                break
        if ok:
            bounded += 1
    # Benettin Lyapunov for canonical preset
    s1 = np.array([0.2, 0.1, 0.1])
    for _ in range(5000):
        s1 = rk4_step(s1, 0.004)
    eps = 1e-7
    s2 = s1 + np.array([eps, 0.0, 0.0])
    lyap_sum, steps, dt = 0.0, 20000, 0.004
    for _ in range(steps):
        s1 = rk4_step(s1, dt)
        s2 = rk4_step(s2, dt)
        d = np.linalg.norm(s2 - s1)
        lyap_sum += np.log(d / eps)
        s2 = s1 + (s2 - s1) * (eps / d)
    lam1 = lyap_sum / (steps * dt)
    print(f"Pikovsky-Rabinovich 1981: bounded={bounded}/{len(presets)}, lambda_1={lam1:.4f}")
    assert bounded == len(presets) and lam1 > 0.01
