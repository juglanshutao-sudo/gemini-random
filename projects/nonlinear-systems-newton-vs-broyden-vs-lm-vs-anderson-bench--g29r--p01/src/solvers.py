import numpy as np


def _validate_x0(x0):
    x = np.asarray(x0, dtype=float).copy()
    if x.ndim != 1 or x.size == 0 or not np.all(np.isfinite(x)):
        raise ValueError("x0 must be a non-empty 1D finite array")
    return x


def _fd_jacobian(F, x, f0=None, eps=1e-7):
    x = np.asarray(x, dtype=float)
    n = x.size
    if f0 is None:
        f0 = np.asarray(F(x), dtype=float)
        extra_fevs = 1
    else:
        f0 = np.asarray(f0, dtype=float)
        extra_fevs = 0
    J = np.empty((f0.size, n), dtype=float)
    for j in range(n):
        h = eps * max(1.0, abs(x[j]))
        xp = x.copy()
        xp[j] += h
        J[:, j] = (np.asarray(F(xp), dtype=float) - f0) / h
    return J, n + extra_fevs


def newton_raphson(F, x0, J_fn=None, tol=1e-10, max_iter=100, c1=1e-4):
    """Damped Newton-Raphson with Armijo backtracking on 0.5*||F(x)||^2."""
    x = _validate_x0(x0)
    fx = np.asarray(F(x), dtype=float)
    fevs, jevs = 1, 0
    res = float(np.linalg.norm(fx))
    hist = [res]
    stop_reason = "max_iter"
    for _ in range(max_iter):
        if res < tol:
            stop_reason = "converged"
            break
        if J_fn is not None:
            J = np.asarray(J_fn(x), dtype=float)
            jevs += 1
        else:
            J, df = _fd_jacobian(F, x, f0=fx)
            fevs += df
        try:
            step = np.linalg.solve(J, -fx)
        except np.linalg.LinAlgError:
            step, *_ = np.linalg.lstsq(J, -fx, rcond=None)
        if not np.all(np.isfinite(step)):
            stop_reason = "non_finite_step"
            break
        phi0 = 0.5 * res * res
        dphi0 = float(np.dot(fx, J @ step))
        alpha = 1.0
        accepted = False
        for _ls in range(20):
            xn = x + alpha * step
            fn = np.asarray(F(xn), dtype=float)
            fevs += 1
            if np.all(np.isfinite(fn)):
                rn = float(np.linalg.norm(fn))
                if 0.5 * rn * rn <= phi0 + c1 * alpha * min(dphi0, -1e-16 * phi0):
                    x, fx, res = xn, fn, rn
                    accepted = True
                    break
            alpha *= 0.5
        if not accepted:
            stop_reason = "line_search_stagnation"
            break
        hist.append(res)
    if res < tol:
        stop_reason = "converged"
    return x, hist, {"fevs": fevs, "jevs": jevs, "converged": res < tol, "stop_reason": stop_reason}


def broyden_good(F, x0, J_fn=None, tol=1e-10, max_iter=150, c1=1e-4):
    """Good Broyden quasi-Newton with Armijo backtracking and Jacobian restart."""
    x = _validate_x0(x0)
    fx = np.asarray(F(x), dtype=float)
    fevs, jevs = 1, 0
    if J_fn is not None:
        B = np.asarray(J_fn(x), dtype=float).copy()
        jevs += 1
    else:
        B, df = _fd_jacobian(F, x, f0=fx)
        fevs += df
    res = float(np.linalg.norm(fx))
    hist = [res]
    stop_reason = "max_iter"
    restarts = 0
    for _ in range(max_iter):
        if res < tol:
            stop_reason = "converged"
            break
        try:
            step = np.linalg.solve(B, -fx)
        except np.linalg.LinAlgError:
            step, *_ = np.linalg.lstsq(B, -fx, rcond=None)
        if not np.all(np.isfinite(step)):
            stop_reason = "non_finite_step"
            break
        alpha = 1.0
        accepted = False
        for _ls in range(15):
            xn = x + alpha * step
            fn = np.asarray(F(xn), dtype=float)
            fevs += 1
            if np.all(np.isfinite(fn)):
                rn = float(np.linalg.norm(fn))
                if rn <= (1.0 - c1 * alpha) * res or rn < tol:
                    accepted = True
                    break
            alpha *= 0.5
        if not accepted:
            if restarts < 3:
                restarts += 1
                if J_fn is not None:
                    B = np.asarray(J_fn(x), dtype=float).copy()
                    jevs += 1
                else:
                    B, df = _fd_jacobian(F, x, f0=fx)
                    fevs += df
                continue
            stop_reason = "line_search_stagnation"
            break
        s = xn - x
        y = fn - fx
        s_norm2 = float(np.dot(s, s))
        if s_norm2 > 1e-28:
            B = B + np.outer(y - B @ s, s) / s_norm2
        x, fx, res = xn, fn, rn
        hist.append(res)
    if res < tol:
        stop_reason = "converged"
    return x, hist, {"fevs": fevs, "jevs": jevs, "converged": res < tol, "stop_reason": stop_reason}


def levenberg_marquardt(F, x0, J_fn=None, tol=1e-10, max_iter=150, lam0=1e-2):
    """Levenberg-Marquardt with Nielsen trust-region gain-ratio damping update."""
    x = _validate_x0(x0)
    fx = np.asarray(F(x), dtype=float)
    fevs, jevs = 1, 0
    res = float(np.linalg.norm(fx))
    hist = [res]
    lam = float(lam0)
    nu = 2.0
    n = x.size
    I = np.eye(n)
    stop_reason = "max_iter"
    for _ in range(max_iter):
        if res < tol:
            stop_reason = "converged"
            break
        if J_fn is not None:
            J = np.asarray(J_fn(x), dtype=float)
            jevs += 1
        else:
            J, df = _fd_jacobian(F, x, f0=fx)
            fevs += df
        JTJ = J.T @ J
        g = J.T @ fx
        diag = np.maximum(np.diag(JTJ), 1e-6)
        accepted = False
        for _tr in range(15):
            A = JTJ + lam * np.diag(diag)
            try:
                s = np.linalg.solve(A, -g)
            except np.linalg.LinAlgError:
                s, *_ = np.linalg.lstsq(A + 1e-8 * I, -g, rcond=None)
            xn = x + s
            fn = np.asarray(F(xn), dtype=float)
            fevs += 1
            if not np.all(np.isfinite(fn)):
                lam = min(lam * nu, 1e12)
                nu *= 2.0
                continue
            rn = float(np.linalg.norm(fn))
            actual_red = 0.5 * (res * res - rn * rn)
            pred_vec = fx + J @ s
            pred_red = 0.5 * (res * res - float(np.dot(pred_vec, pred_vec)))
            rho = actual_red / max(pred_red, 1e-30)
            if rho > 0.0 and rn < res:
                x, fx, res = xn, fn, rn
                lam = max(lam * max(1.0 / 3.0, 1.0 - (2.0 * rho - 1.0) ** 3), 1e-12)
                nu = 2.0
                accepted = True
                break
            lam = min(lam * nu, 1e12)
            nu *= 2.0
        if not accepted:
            stop_reason = "trust_region_stagnation"
            break
        hist.append(res)
    if res < tol:
        stop_reason = "converged"
    return x, hist, {"fevs": fevs, "jevs": jevs, "converged": res < tol, "stop_reason": stop_reason}


def anderson_acceleration(F, x0, m=5, beta=0.1, tol=1e-10, max_iter=200, precond=None):
    """Safeguarded Anderson Acceleration (Type-II) with optional preconditioner."""
    x = _validate_x0(x0)
    fx = np.asarray(F(x), dtype=float)
    fevs = 1
    res = float(np.linalg.norm(fx))
    hist = [res]
    xs, fs = [], []
    stop_reason = "max_iter"
    for _ in range(max_iter):
        if res < tol:
            stop_reason = "converged"
            break
        r_eff = precond(fx) if precond is not None else fx
        g = x - beta * r_eff
        f = g - x
        xs.append(x.copy())
        fs.append(f.copy())
        if len(xs) > m + 1:
            xs.pop(0)
            fs.pop(0)
        k = len(xs) - 1
        if k == 0:
            xn = g
        else:
            dF = np.column_stack([fs[i + 1] - fs[i] for i in range(k)])
            dX = np.column_stack([xs[i + 1] - xs[i] for i in range(k)])
            gamma, *_ = np.linalg.lstsq(dF, fs[-1], rcond=1e-10)
            xn = g - (dX + dF) @ gamma
        if not np.all(np.isfinite(xn)):
            xs.clear()
            fs.clear()
            xn = g
        fn = np.asarray(F(xn), dtype=float)
        fevs += 1
        rn = float(np.linalg.norm(fn)) if np.all(np.isfinite(fn)) else float("inf")
        if rn > 5.0 * max(res, 1.0):
            # Safeguard restart with damped step
            xs.clear()
            fs.clear()
            xn = x - 0.5 * beta * r_eff
            fn = np.asarray(F(xn), dtype=float)
            fevs += 1
            rn = float(np.linalg.norm(fn)) if np.all(np.isfinite(fn)) else float("inf")
        if not np.isfinite(rn):
            stop_reason = "non_finite_residual"
            break
        x, fx, res = xn, fn, rn
        hist.append(res)
    if res < tol:
        stop_reason = "converged"
    return x, hist, {"fevs": fevs, "jevs": 0, "converged": res < tol, "stop_reason": stop_reason}
