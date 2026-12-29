"""2D Anisotropic Poisson PDE iterative solvers: CG, PCG-Jacobi, PCG-IC0, GMRES(m), GMG (Point-GS & Line-GS)."""

from __future__ import annotations
import numpy as np
from scipy import sparse
from scipy.linalg import solve_banded
from scipy.sparse.linalg import spsolve_triangular


def build_anisotropic_poisson_2d(n: int, eps_x: float = 1.0) -> tuple[sparse.csr_matrix, np.ndarray, np.ndarray]:
    """Assemble 5-point 2D anisotropic Poisson matrix -eps_x*u_xx - u_yy = f on an n x n interior grid."""
    if n < 3:
        raise ValueError(f"Grid size n must be >= 3, got {n}")
    if eps_x <= 0.0:
        raise ValueError(f"Anisotropy eps_x must be > 0, got {eps_x}")
    h = 1.0 / (n + 1)
    inv_h2 = 1.0 / (h * h)
    m = n * n

    diag_main = np.full(m, 2.0 * (eps_x + 1.0) * inv_h2, dtype=np.float64)
    off_x = np.full(m - 1, -eps_x * inv_h2, dtype=np.float64)
    for i in range(1, n):
        off_x[i * n - 1] = 0.0
    off_y = np.full(m - n, -1.0 * inv_h2, dtype=np.float64)

    A = sparse.diags(
        [off_y, off_x, diag_main, off_x, off_y],
        offsets=[-n, -1, 0, 1, n],
        shape=(m, m),
        format="csr",
    )
    A.sort_indices()

    xs = np.linspace(h, 1.0 - h, n)
    ys = np.linspace(h, 1.0 - h, n)
    X, Y = np.meshgrid(xs, ys)
    u_exact = (
        X * (1.0 - X) * Y * (1.0 - Y) * (1.0 + 3.0 * np.exp(-35.0 * ((X - 0.35) ** 2 + (Y - 0.65) ** 2)))
        + 0.15 * np.sin(2.0 * np.pi * X * X) * np.sin(3.0 * np.pi * Y)
    ).ravel()
    b = A @ u_exact
    return A, b, u_exact


def solve_cg(
    A: sparse.csr_matrix,
    b: np.ndarray,
    tol: float = 1e-8,
    max_iter: int = 300,
    M_inv=None,
    work_per_iter: float = 1.0,
) -> dict:
    """Conjugate Gradient with optional SPD preconditioner and explicit work_units tracking."""
    x = np.zeros_like(b, dtype=np.float64)
    r = b.astype(np.float64, copy=True)
    b_norm = float(np.linalg.norm(b))
    if b_norm == 0.0:
        return {"x": x, "residuals": [0.0], "work_curve": [0.0], "iters": 0, "matvecs": 0, "work_units": 0.0, "converged": True}
    z = M_inv(r) if M_inv is not None else r.copy()
    p = z.copy()
    rz_old = float(np.dot(r, z))
    residuals = [1.0]
    work_curve = [0.0]
    matvecs = 0
    for _ in range(1, max_iter + 1):
        Ap = A @ p
        matvecs += 1
        pAp = float(np.dot(p, Ap))
        if not (pAp > 0.0):
            break
        alpha = rz_old / pAp
        x = x + alpha * p
        r = r - alpha * Ap
        rel = float(np.linalg.norm(r) / b_norm)
        residuals.append(rel)
        work_curve.append(round(matvecs * work_per_iter, 2))
        if rel <= tol:
            break
        z = M_inv(r) if M_inv is not None else r.copy()
        rz_new = float(np.dot(r, z))
        if not (rz_old > 0.0) or not (rz_new >= 0.0):
            break
        beta = rz_new / rz_old
        p = z + beta * p
        rz_old = rz_new
    return {
        "x": x,
        "residuals": residuals,
        "work_curve": work_curve,
        "iters": len(residuals) - 1,
        "matvecs": matvecs,
        "work_units": work_curve[-1],
        "converged": bool(residuals[-1] <= tol),
    }


def make_jacobi_precond(A: sparse.csr_matrix):
    inv_d = 1.0 / A.diagonal()
    return lambda r: inv_d * r


def make_ic0_precond(A: sparse.csr_matrix):
    """Incomplete Cholesky IC(0) on lower triangular sparsity pattern with Manteuffel shift fallback."""
    L = sparse.tril(A, format="csc").copy().astype(np.float64)
    L.sort_indices()
    n = A.shape[0]
    indptr, indices, data = L.indptr, L.indices, L.data
    col_maps = [{indices[p]: p for p in range(indptr[j], indptr[j + 1])} for j in range(n)]

    for j in range(n):
        diag_pos = col_maps[j][j]
        val = data[diag_pos]
        if val <= 0.0:
            val = max(float(A[j, j]) * 0.1, 1e-6)
        L_jj = np.sqrt(val)
        data[diag_pos] = L_jj
        for p in range(indptr[j], indptr[j + 1]):
            if indices[p] > j:
                data[p] /= L_jj
        for p in range(indptr[j], indptr[j + 1]):
            i = indices[p]
            if i <= j:
                continue
            L_ij = data[p]
            cmap_i = col_maps[i]
            for q in range(p, indptr[j + 1]):
                k = indices[q]
                if k in cmap_i:
                    data[cmap_i[k]] -= L_ij * data[q]

    L_csr = L.tocsr()
    LT_csr = L.T.tocsr()

    def apply_ic0(r: np.ndarray) -> np.ndarray:
        y = spsolve_triangular(L_csr, r, lower=True)
        return spsolve_triangular(LT_csr, y, lower=False)

    return apply_ic0


def solve_gmres(A: sparse.csr_matrix, b: np.ndarray, restart: int = 20, tol: float = 1e-8, max_matvecs: int = 300) -> dict:
    """Restarted GMRES(m) respecting strict max_matvecs budget and verifying true residual."""
    n = len(b)
    x = np.zeros(n, dtype=np.float64)
    b_norm = float(np.linalg.norm(b))
    if b_norm == 0.0:
        return {"x": x, "residuals": [0.0], "work_curve": [0.0], "iters": 0, "matvecs": 0, "work_units": 0.0, "converged": True}
    r = b.astype(np.float64, copy=True)
    residuals = [1.0]
    work_curve = [0.0]
    matvecs = 0

    while matvecs < max_matvecs and residuals[-1] > tol:
        beta = float(np.linalg.norm(r))
        if beta == 0.0:
            break
        m = min(restart, max_matvecs - matvecs)
        if m <= 0:
            break
        V = np.zeros((m + 1, n), dtype=np.float64)
        H = np.zeros((m + 1, m), dtype=np.float64)
        V[0] = r / beta
        g = np.zeros(m + 1, dtype=np.float64)
        g[0] = beta
        cs = np.zeros(m, dtype=np.float64)
        sn = np.zeros(m, dtype=np.float64)

        k_done = 0
        for j in range(m):
            w = A @ V[j]
            matvecs += 1
            for i in range(j + 1):
                H[i, j] = float(np.dot(w, V[i]))
                w = w - H[i, j] * V[i]
            H[j + 1, j] = float(np.linalg.norm(w))
            if H[j + 1, j] > 1e-14:
                V[j + 1] = w / H[j + 1, j]
            for i in range(j):
                tmp = cs[i] * H[i, j] + sn[i] * H[i + 1, j]
                H[i + 1, j] = -sn[i] * H[i, j] + cs[i] * H[i + 1, j]
                H[i, j] = tmp
            denom = np.hypot(H[j, j], H[j + 1, j])
            if denom < 1e-15:
                cs[j], sn[j] = 1.0, 0.0
            else:
                cs[j] = H[j, j] / denom
                sn[j] = H[j + 1, j] / denom
            H[j, j] = cs[j] * H[j, j] + sn[j] * H[j + 1, j]
            H[j + 1, j] = 0.0
            g[j + 1] = -sn[j] * g[j]
            g[j] = cs[j] * g[j]
            k_done = j + 1
            rel = float(abs(g[j + 1]) / b_norm)
            residuals.append(rel)
            work_curve.append(float(matvecs))
            if rel <= tol:
                break

        H_sub = H[:k_done, :k_done]
        try:
            y = np.linalg.solve(H_sub, g[:k_done])
        except np.linalg.LinAlgError:
            y, _, _, _ = np.linalg.lstsq(H_sub, g[:k_done], rcond=None)
        x = x + V[:k_done].T @ y

        if residuals[-1] <= tol or matvecs >= max_matvecs:
            # Verify true residual without overrunning budget
            true_rel = float(np.linalg.norm(b - A @ x) / b_norm)
            residuals[-1] = true_rel
            if true_rel <= tol or matvecs >= max_matvecs:
                break
        r = b - A @ x
        matvecs += 1
        residuals[-1] = float(np.linalg.norm(r) / b_norm)
        work_curve[-1] = float(matvecs)

    return {
        "x": x,
        "residuals": residuals,
        "work_curve": work_curve,
        "iters": len(residuals) - 1,
        "matvecs": matvecs,
        "work_units": float(matvecs),
        "converged": bool(residuals[-1] <= tol),
    }


def _rb_gs_smooth(u: np.ndarray, f: np.ndarray, eps_x: float, h: float, steps: int = 2) -> np.ndarray:
    n = u.shape[0]
    inv_h2 = 1.0 / (h * h)
    denom = 2.0 * (eps_x + 1.0) * inv_h2
    u_pad = np.zeros((n + 2, n + 2), dtype=np.float64)
    u_pad[1:-1, 1:-1] = u
    idx_i, idx_j = np.indices((n, n))
    red = (idx_i + idx_j) % 2 == 0
    black = ~red
    for _ in range(steps):
        for mask in (red, black):
            rhs = (
                f
                + eps_x * inv_h2 * (u_pad[1:-1, :-2] + u_pad[1:-1, 2:])
                + inv_h2 * (u_pad[:-2, 1:-1] + u_pad[2:, 1:-1])
            )
            u_pad[1:-1, 1:-1][mask] = rhs[mask] / denom
    return u_pad[1:-1, 1:-1].copy()


def _y_line_gs_smooth(u: np.ndarray, f: np.ndarray, eps_x: float, h: float, steps: int = 2) -> np.ndarray:
    """Zebra y-line Gauss-Seidel smoother: solves strongly-coupled vertical lines exactly via banded tridiagonal solve."""
    n = u.shape[0]
    inv_h2 = 1.0 / (h * h)
    ab = np.zeros((3, n), dtype=np.float64)
    ab[0, 1:] = -1.0 * inv_h2
    ab[1, :] = 2.0 * (eps_x + 1.0) * inv_h2
    ab[2, :-1] = -1.0 * inv_h2

    u_pad = np.zeros((n + 2, n + 2), dtype=np.float64)
    u_pad[1:-1, 1:-1] = u
    for _ in range(steps):
        for parity in (0, 1):
            for j in range(parity, n, 2):
                rhs = f[:, j] + eps_x * inv_h2 * (u_pad[1:-1, j] + u_pad[1:-1, j + 2])
                u_pad[1:-1, j + 1] = solve_banded((1, 1), ab, rhs)
    return u_pad[1:-1, 1:-1].copy()


def _residual_2d(u: np.ndarray, f: np.ndarray, eps_x: float, h: float) -> np.ndarray:
    n = u.shape[0]
    inv_h2 = 1.0 / (h * h)
    u_pad = np.zeros((n + 2, n + 2), dtype=np.float64)
    u_pad[1:-1, 1:-1] = u
    Au = (
        2.0 * (eps_x + 1.0) * inv_h2 * u_pad[1:-1, 1:-1]
        - eps_x * inv_h2 * (u_pad[1:-1, :-2] + u_pad[1:-1, 2:])
        - inv_h2 * (u_pad[:-2, 1:-1] + u_pad[2:, 1:-1])
    )
    return f - Au


def _restrict_fw(r_fine: np.ndarray) -> np.ndarray:
    n_f = r_fine.shape[0]
    r_pad = np.zeros((n_f + 2, n_f + 2), dtype=np.float64)
    r_pad[1:-1, 1:-1] = r_fine
    c = slice(2, n_f + 1, 2)
    cm = slice(1, n_f, 2)
    cp = slice(3, n_f + 2, 2)
    return (
        4.0 * r_pad[c, c]
        + 2.0 * (r_pad[cm, c] + r_pad[cp, c] + r_pad[c, cm] + r_pad[c, cp])
        + (r_pad[cm, cm] + r_pad[cm, cp] + r_pad[cp, cm] + r_pad[cp, cp])
    ) / 16.0


def _prolong_bilinear(e_coarse: np.ndarray) -> np.ndarray:
    n_c = e_coarse.shape[0]
    n_f = 2 * n_c + 1
    ec = np.zeros((n_c + 2, n_c + 2), dtype=np.float64)
    ec[1:-1, 1:-1] = e_coarse
    ef = np.zeros((n_f, n_f), dtype=np.float64)
    ef[1::2, 1::2] = ec[1:-1, 1:-1]
    ef[1::2, 0::2] = 0.5 * (ec[1:-1, :-1] + ec[1:-1, 1:])
    ef[0::2, 1::2] = 0.5 * (ec[:-1, 1:-1] + ec[1:, 1:-1])
    ef[0::2, 0::2] = 0.25 * (ec[:-1, :-1] + ec[:-1, 1:] + ec[1:, :-1] + ec[1:, 1:])
    return ef


def _v_cycle(u: np.ndarray, f: np.ndarray, eps_x: float, h: float, smoother: str = "point", nu1: int = 2, nu2: int = 2) -> np.ndarray:
    n = u.shape[0]
    smooth_fn = _y_line_gs_smooth if smoother == "line" else _rb_gs_smooth
    if n <= 3:
        return _y_line_gs_smooth(u, f, eps_x, h, steps=20)
    u = smooth_fn(u, f, eps_x, h, steps=nu1)
    r = _residual_2d(u, f, eps_x, h)
    r_c = _restrict_fw(r)
    e_c = _v_cycle(np.zeros_like(r_c), r_c, eps_x, 2.0 * h, smoother=smoother, nu1=nu1, nu2=nu2)
    u = u + _prolong_bilinear(e_c)
    u = smooth_fn(u, f, eps_x, h, steps=nu2)
    return u


def solve_multigrid_vcycle(
    n: int,
    b: np.ndarray,
    eps_x: float = 1.0,
    tol: float = 1e-8,
    max_cycles: int = 45,
    smoother: str = "point",
) -> dict:
    """Geometric Multigrid V-Cycle solver (smoother='point' or 'line') for n = 2^k - 1 > 0."""
    if n <= 0 or ((n + 1) & n) != 0:
        raise ValueError(f"Multigrid requires n = 2^k - 1 > 0, got {n}")
    if eps_x <= 0.0:
        raise ValueError(f"eps_x must be > 0, got {eps_x}")
    if b.shape != (n * n,):
        raise ValueError(f"Expected b shape ({n*n},), got {b.shape}")
    h = 1.0 / (n + 1)
    f = b.reshape((n, n))
    u = np.zeros((n, n), dtype=np.float64)
    b_norm = float(np.linalg.norm(b))
    if b_norm == 0.0:
        return {"x": u.ravel(), "residuals": [0.0], "work_curve": [0.0], "iters": 0, "work_units": 0.0, "converged": True}
    residuals = [1.0]
    work_curve = [0.0]
    # Geometric series sum of fine-grid work units for V(2,2): (nu1 + nu2 + 1 residual) * 4/3; line-GS costs ~1.5x point-GS
    work_per_cycle = (5.0 * 4.0 / 3.0) * (1.5 if smoother == "line" else 1.0)
    for cyc in range(1, max_cycles + 1):
        u = _v_cycle(u, f, eps_x, h, smoother=smoother, nu1=2, nu2=2)
        r = _residual_2d(u, f, eps_x, h)
        rel = float(np.linalg.norm(r) / b_norm)
        residuals.append(rel)
        work_curve.append(round(cyc * work_per_cycle, 2))
        if rel <= tol:
            break
    return {
        "x": u.ravel(),
        "residuals": residuals,
        "work_curve": work_curve,
        "iters": len(residuals) - 1,
        "work_units": work_curve[-1],
        "converged": bool(residuals[-1] <= tol),
    }
