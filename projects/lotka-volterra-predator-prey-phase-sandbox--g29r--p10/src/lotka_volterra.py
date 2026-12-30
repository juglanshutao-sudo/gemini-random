import math


def _check_pos_num(val, name):
    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val) or val <= 0.0:
        raise ValueError(f"{name} must be a positive finite number")
    return float(val)


def invariant_H(x, y, alpha=1.1, beta=0.4, delta=0.1, gamma=0.4):
    x = _check_pos_num(x, "x")
    y = _check_pos_num(y, "y")
    alpha = _check_pos_num(alpha, "alpha")
    beta = _check_pos_num(beta, "beta")
    delta = _check_pos_num(delta, "delta")
    gamma = _check_pos_num(gamma, "gamma")
    return delta * x - gamma * math.log(x) + beta * y - alpha * math.log(y)


def simulate_rk4(x0, y0, alpha=1.1, beta=0.4, delta=0.1, gamma=0.4, dt=0.02, steps=500):
    x = _check_pos_num(x0, "x0")
    y = _check_pos_num(y0, "y0")
    alpha = _check_pos_num(alpha, "alpha")
    beta = _check_pos_num(beta, "beta")
    delta = _check_pos_num(delta, "delta")
    gamma = _check_pos_num(gamma, "gamma")
    dt = _check_pos_num(dt, "dt")
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 1:
        raise ValueError("steps must be an integer >= 1")

    def deriv(px, py):
        return (alpha * px - beta * px * py, delta * px * py - gamma * py)

    traj = [(0.0, x, y, invariant_H(x, y, alpha, beta, delta, gamma))]
    for i in range(1, steps + 1):
        k1x, k1y = deriv(x, y)
        k2x, k2y = deriv(x + 0.5 * dt * k1x, y + 0.5 * dt * k1y)
        k3x, k3y = deriv(x + 0.5 * dt * k2x, y + 0.5 * dt * k2y)
        k4x, k4y = deriv(x + dt * k3x, y + dt * k3y)
        x = x + (dt / 6.0) * (k1x + 2 * k2x + 2 * k3x + k4x)
        y = y + (dt / 6.0) * (k1y + 2 * k2y + 2 * k3y + k4y)
        if not (math.isfinite(x) and math.isfinite(y)) or x <= 0.0 or y <= 0.0:
            raise ArithmeticError("RK4 step diverged or overshot non-positive population; reduce dt")
        traj.append((i * dt, x, y, invariant_H(x, y, alpha, beta, delta, gamma)))
    return traj
