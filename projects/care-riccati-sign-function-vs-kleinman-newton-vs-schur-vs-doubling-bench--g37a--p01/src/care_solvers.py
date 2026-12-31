import numpy as np
from scipy.linalg import schur, solve_continuous_lyapunov


def make_care_problem(n: int, scale: float = 1.0, seed: int = 42):
    rng = np.random.default_rng(seed)
    Q_orth, _ = np.linalg.qr(rng.standard_normal((n, n)))
    eigs = -np.geomspace(0.5, 0.5 * scale, n)
    A = Q_orth @ np.diag(eigs) @ Q_orth.T + 0.15 * (rng.standard_normal((n, n)) - rng.standard_normal((n, n))) / np.sqrt(n)
    max_re = float(np.max(np.real(np.linalg.eigvals(A))))
    if max_re >= -0.1:
        A -= (max_re + 0.5) * np.eye(n)
    m = max(2, n // 2)
    B = rng.standard_normal((n, m)) / np.sqrt(n)
    R = np.eye(m)
    U, _ = np.linalg.qr(rng.standard_normal((n, n)))
    q_eigs = np.geomspace(1.0, max(2.0, scale), n)
    Q = U @ np.diag(q_eigs) @ U.T
    Q = 0.5 * (Q + Q.T)
    G = B @ np.linalg.solve(R, B.T)
    G = 0.5 * (G + G.T)
    return A, B, Q, R, G


def care_residual(A: np.ndarray, G: np.ndarray, Q: np.ndarray, X: np.ndarray) -> float:
    R_mat = A.T @ X + X @ A - X @ G @ X + Q
    # Standard backward-error normalization
    denom = float(
        np.linalg.norm(A.T @ X, "fro")
        + np.linalg.norm(X @ A, "fro")
        + np.linalg.norm(X @ G @ X, "fro")
        + np.linalg.norm(Q, "fro")
    )
    return float(np.linalg.norm(R_mat, "fro") / max(denom, 1.0))


def solve_care_schur(A: np.ndarray, G: np.ndarray, Q: np.ndarray) -> np.ndarray:
    n = A.shape[0]
    H = np.block([[A, -G], [-Q, -A.T]])
    T, Z, sdim = schur(H, output="real", sort="lhp")
    if sdim != n:
        raise ValueError(f"Hamiltonian has {sdim} LHP eigenvalues, expected {n}")
    U11 = Z[:n, :n]
    U21 = Z[n:, :n]
    X = np.linalg.solve(U11.T, U21.T).T
    return 0.5 * (X + X.T)


def solve_care_sign(A: np.ndarray, G: np.ndarray, Q: np.ndarray, max_iter: int = 60, tol: float = 1e-12) -> np.ndarray:
    n = A.shape[0]
    Z = np.block([[A, -G], [-Q, -A.T]]).astype(np.float64)
    for _ in range(max_iter):
        sign_det, logabsdet = np.linalg.slogdet(Z)
        if sign_det == 0 or not np.isfinite(logabsdet):
            raise ValueError("Hamiltonian matrix is singular (imaginary-axis eigenvalues)")
        c = np.exp(logabsdet / (2 * n)) if logabsdet > -500 else 1.0
        try:
            Z_inv = np.linalg.inv(Z)
        except np.linalg.LinAlgError as exc:
            raise ValueError("Hamiltonian matrix is singular during sign iteration") from exc
        Z_next = 0.5 * (Z / c + c * Z_inv)
        if np.linalg.norm(Z_next - Z, "fro") <= tol * max(1.0, np.linalg.norm(Z_next, "fro")):
            Z = Z_next
            break
        Z = Z_next
    W11 = Z[:n, :n] + np.eye(n)
    W12 = Z[:n, n:]
    W21 = Z[n:, :n]
    W22 = Z[n:, n:] + np.eye(n)
    M = np.vstack([W12, W22])
    rhs = -np.vstack([W11, W21])
    X, _, _, _ = np.linalg.lstsq(M, rhs, rcond=None)
    return 0.5 * (X + X.T)


def solve_care_kleinman(A: np.ndarray, G: np.ndarray, Q: np.ndarray, max_iter: int = 30, tol: float = 1e-12) -> np.ndarray:
    if float(np.max(np.real(np.linalg.eigvals(A)))) >= 0.0:
        raise ValueError("Kleinman-Newton with X0=0 requires strictly Hurwitz open-loop matrix A")
    n = A.shape[0]
    X = np.zeros((n, n), dtype=np.float64)
    for _ in range(max_iter):
        Acl = A - G @ X
        rhs = -(Q + X @ G @ X)
        X_next = solve_continuous_lyapunov(Acl.T, rhs)
        X_next = 0.5 * (X_next + X_next.T)
        if np.linalg.norm(X_next - X, "fro") <= tol * max(1.0, np.linalg.norm(X_next, "fro")):
            X = X_next
            break
        X = X_next
    if float(np.max(np.real(np.linalg.eigvals(A - G @ X)))) >= 0.0:
        raise ValueError("Kleinman-Newton failed to produce a stabilizing closed-loop solution")
    return X


def solve_care_sda(A: np.ndarray, G: np.ndarray, Q: np.ndarray, gamma: float = None, max_iter: int = 40, tol: float = 1e-12) -> np.ndarray:
    n = A.shape[0]
    I = np.eye(n)
    if gamma is None:
        # Scale-aware Cayley parameter based on Frobenius norm of A
        gamma = max(1.0, float(np.linalg.norm(A, "fro") / np.sqrt(n)))
    Ag = A - gamma * I
    try:
        Ag_inv = np.linalg.inv(Ag)
        W = Ag.T + Q @ Ag_inv @ G
        W_inv = np.linalg.inv(W)
    except np.linalg.LinAlgError as exc:
        raise ValueError(f"Singular Cayley transform matrix at gamma={gamma}") from exc
    Ak = I + 2.0 * gamma * (Ag_inv - Ag_inv @ G @ W_inv @ Q @ Ag_inv)
    Gk = 2.0 * gamma * (Ag_inv @ G @ W_inv)
    Hk = 2.0 * gamma * (W_inv @ Q @ Ag_inv)
    Gk = 0.5 * (Gk + Gk.T)
    Hk = 0.5 * (Hk + Hk.T)
    for _ in range(max_iter):
        M1 = np.linalg.inv(I + Gk @ Hk)
        M2 = np.linalg.inv(I + Hk @ Gk)
        A_next = Ak @ M1 @ Ak
        G_next = Gk + Ak @ M1 @ Gk @ Ak.T
        H_next = Hk + Ak.T @ M2 @ Hk @ Ak
        H_next = 0.5 * (H_next + H_next.T)
        G_next = 0.5 * (G_next + G_next.T)
        if np.linalg.norm(H_next - Hk, "fro") <= tol * max(1.0, np.linalg.norm(H_next, "fro")):
            return H_next
        Ak, Gk, Hk = A_next, G_next, H_next
    return Hk


SOLVERS = {
    "Hamiltonian Schur": solve_care_schur,
    "Matrix Sign": solve_care_sign,
    "Kleinman-Newton": solve_care_kleinman,
    "SDA Doubling": solve_care_sda,
}
