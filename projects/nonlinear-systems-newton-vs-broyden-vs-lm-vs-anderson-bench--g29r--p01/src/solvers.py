import numpy as np

def _fd_jacobian(F, x, eps=1e-7):
    x = np.asarray(x, dtype=float)
    f0 = np.asarray(F(x), dtype=float)
    n = len(x)
    J = np.zeros((len(f0), n), dtype=float)
    for j in range(n):
        h = eps * max(1.0, abs(x[j]))
        xp = x.copy()
        xp[j] += h
        J[:, j] = (np.asarray(F(xp), dtype=float) - f0) / h
    return J

def newton_raphson(F, x0, J_fn=None, tol=1e-10, max_iter=80):
    x = np.asarray(x0, dtype=float).copy()
    if not np.all(np.isfinite(x)):
        raise ValueError("Initial guess must be finite")
    hist = []
    fevs = 0
    for _ in range(max_iter):
        fx = np.asarray(F(x), dtype=float); fevs += 1
        res = float(np.linalg.norm(fx))
        hist.append(res)
        if res < tol:
            break
        J = np.asarray(J_fn(x), dtype=float) if J_fn is not None else _fd_jacobian(F, x)
        if J_fn is None:
            fevs += len(x)
        try:
            step = np.linalg.solve(J, -fx)
        except np.linalg.LinAlgError:
            step = np.linalg.lstsq(J, -fx, rcond=None)[0]
        # Backtracking Armijo line search on ||F||^2
        alpha = 1.0
        for _ in range(10):
            xn = x + alpha * step
            fn = np.asarray(F(xn), dtype=float); fevs += 1
            if np.linalg.norm(fn) < res or alpha < 1e-3:
                x = xn
                break
            alpha *= 0.5
    return x, hist, fevs

def broyden_good(F, x0, J_fn=None, tol=1e-10, max_iter=150):
    x = np.asarray(x0, dtype=float).copy()
    if not np.all(np.isfinite(x)):
        raise ValueError("Initial guess must be finite")
    fx = np.asarray(F(x), dtype=float)
    fevs = 1
    B = np.asarray(J_fn(x), dtype=float) if J_fn is not None else _fd_jacobian(F, x)
    if J_fn is None:
        fevs += len(x)
    hist = [float(np.linalg.norm(fx))]
    for _ in range(max_iter):
        if hist[-1] < tol:
            break
        try:
            s = np.linalg.solve(B, -fx)
        except np.linalg.LinAlgError:
            s = np.linalg.lstsq(B, -fx, rcond=None)[0]
        s_norm2 = float(np.dot(s, s))
        if s_norm2 < 1e-28:
            break
        xn = x + s
        fn = np.asarray(F(xn), dtype=float); fevs += 1
        y = fn - fx
        B = B + np.outer(y - B @ s, s) / s_norm2
        x, fx = xn, fn
        hist.append(float(np.linalg.norm(fx)))
    return x, hist, fevs

def levenberg_marquardt(F, x0, J_fn=None, tol=1e-10, max_iter=150, lam0=1e-2):
    x = np.asarray(x0, dtype=float).copy()
    if not np.all(np.isfinite(x)):
        raise ValueError("Initial guess must be finite")
    n = len(x)
    lam = float(lam0)
    fx = np.asarray(F(x), dtype=float); fevs = 1
    res = float(np.linalg.norm(fx))
    hist = [res]
    I = np.eye(n)
    for _ in range(max_iter):
        if res < tol:
            break
        J = np.asarray(J_fn(x), dtype=float) if J_fn is not None else _fd_jacobian(F, x)
        if J_fn is None:
            fevs += n
        JTJ = J.T @ J
        g = J.T @ fx
        accepted = False
        for _ in range(12):
            A = JTJ + lam * np.diag(np.maximum(np.diag(JTJ), 1e-6)) + lam * 1e-6 * I
            try:
                s = np.linalg.solve(A, -g)
            except np.linalg.LinAlgError:
                lam *= 10.0
                continue
            xn = x + s
            fn = np.asarray(F(xn), dtype=float); fevs += 1
            rn = float(np.linalg.norm(fn))
            if rn < res:
                x, fx, res = xn, fn, rn
                lam = max(1e-10, lam * 0.3)
                accepted = True
                break
            lam = min(1e8, lam * 5.0)
        hist.append(res)
        if not accepted:
            break
    return x, hist, fevs

def anderson_acceleration(F, x0, m=5, beta=0.25, tol=1e-10, max_iter=200):
    # Fixed-point map G(x) = x - beta * F(x) with Type-II Anderson mixing
    x = np.asarray(x0, dtype=float).copy()
    if not np.all(np.isfinite(x)):
        raise ValueError("Initial guess must be finite")
    fx = np.asarray(F(x), dtype=float); fevs = 1
    hist = [float(np.linalg.norm(fx))]
    xs, fs = [], []
    for _ in range(max_iter):
        if hist[-1] < tol:
            break
        g = -beta * fx
        xs.append(x.copy())
        fs.append(g.copy())
        if len(xs) > m + 1:
            xs.pop(0); fs.pop(0)
        mk = len(xs) - 1
        if mk == 0:
            xn = x + g
        else:
            dF = np.column_stack([fs[i + 1] - fs[i] for i in range(mk)])
            dX = np.column_stack([xs[i + 1] - xs[i] for i in range(mk)])
            # Regularized least squares min ||dF gamma - g_k||
            gamma, *_ = np.linalg.lstsq(dF, fs[-1], rcond=1e-12)
            xn = xs[-1] + fs[-1] - (dX + dF) @ gamma
        x = xn
        fx = np.asarray(F(x), dtype=float); fevs += 1
        hist.append(float(np.linalg.norm(fx)))
    return x, hist, fevs
