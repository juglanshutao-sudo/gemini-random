import math

def invariant_H(x, y, alpha, beta, delta, gamma):
    if x <= 0 or y <= 0:
        raise ValueError("Populations must be strictly positive")
    return delta * x - gamma * math.log(x) + beta * y - alpha * math.log(y)

def simulate_rk4(x0, y0, alpha=1.1, beta=0.4, delta=0.1, gamma=0.4, dt=0.02, steps=500):
    for v in (x0, y0, alpha, beta, delta, gamma, dt):
        if not math.isfinite(v) or v <= 0:
            raise ValueError("Parameters and initial states must be positive finite")
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 1:
        raise ValueError("steps must be integer >= 1")
    def deriv(x, y):
        return alpha * x - beta * x * y, delta * x * y - gamma * y
    x, y = float(x0), float(y0)
    traj = [(0.0, x, y)]
    for k in range(1, steps + 1):
        k1x, k1y = deriv(x, y)
        k2x, k2y = deriv(x + 0.5 * dt * k1x, y + 0.5 * dt * k1y)
        k3x, k3y = deriv(x + 0.5 * dt * k2x, y + 0.5 * dt * k2y)
        k4x, k4y = deriv(x + dt * k3x, y + dt * k3y)
        x += (dt / 6.0) * (k1x + 2 * k2x + 2 * k3x + k4x)
        y += (dt / 6.0) * (k1y + 2 * k2y + 2 * k3y + k4y)
        traj.append((k * dt, x, y))
    return traj
