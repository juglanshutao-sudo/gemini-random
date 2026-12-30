"""Max-Cut V2: Exact, Greedy, 1-Flip Local Search (diag-safe), and GW-SDP (Riemannian backtracking)."""
import math
import numpy as np

def generate_graph(n: int, mode: str, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    W = np.zeros((n, n), dtype=float)
    if mode == "er":
        for i in range(n):
            for j in range(i + 1, n):
                if rng.random() < 0.35:
                    W[i, j] = W[j, i] = 1.0
    elif mode == "weighted_er":
        for i in range(n):
            for j in range(i + 1, n):
                if rng.random() < 0.40:
                    w = float(rng.uniform(0.5, 5.0))
                    W[i, j] = W[j, i] = w
    elif mode == "bipartite_noisy":
        # 12% intra-part noise edges
        for i in range(n):
            for j in range(i + 1, n):
                same = (i < n // 2) == (j < n // 2)
                p = 0.12 if same else 0.70
                if rng.random() < p:
                    W[i, j] = W[j, i] = 1.0
    elif mode == "spin_glass":
        # Sparse signed J_ij in {-1, +1} (harder for 1-flip LS)
        for i in range(n):
            for j in range(i + 1, n):
                if rng.random() < 0.35:
                    W[i, j] = W[j, i] = -1.0 if rng.random() < 0.5 else 1.0
    else:
        raise ValueError(f"Unknown mode: {mode}")
    return W

def cut_value(W: np.ndarray, x: np.ndarray) -> float:
    return 0.25 * float(np.sum(W) - x @ (W @ x))

def maxcut_exact(W: np.ndarray) -> tuple[float, np.ndarray]:
    n = W.shape[0]
    if n <= 1:
        return 0.0, np.ones(n, dtype=float)
    best_val = -1e18
    best_x = np.ones(n, dtype=float)
    # Fix x[0] = +1 by symmetry
    for mask in range(1 << (n - 1)):
        x = np.ones(n, dtype=float)
        for i in range(1, n):
            if (mask >> (i - 1)) & 1:
                x[i] = -1.0
        val = cut_value(W, x)
        if val > best_val:
            best_val = val
            best_x = x
    return best_val, best_x

def maxcut_greedy(W: np.ndarray, seed: int | None = None) -> tuple[float, np.ndarray]:
    n = W.shape[0]
    if n <= 1:
        return 0.0, np.ones(n, dtype=float)
    order = np.arange(n)
    if seed is not None:
        np.random.default_rng(seed).shuffle(order)
    x = np.zeros(n, dtype=float)
    for i in order:
        score = float(W[i] @ x)
        x[i] = -1.0 if score > 0 else 1.0
    return cut_value(W, x), x

def maxcut_local_search(W: np.ndarray, restarts: int = 1, seed: int = 0) -> tuple[float, np.ndarray]:
    n = W.shape[0]
    if n <= 1:
        return 0.0, np.ones(n, dtype=float)
    rng = np.random.default_rng(seed)
    diag = np.diag(W)
    best_val = -1e18
    best_x = np.ones(n, dtype=float)
    for _ in range(restarts):
        x = rng.choice([-1.0, 1.0], size=n)
        for _step in range(5 * n):
            # True flip gain handling potential non-zero diag(W): x_i * (W_i @ x) - W_ii
            gains = x * (W @ x) - diag
            idx = int(np.argmax(gains))
            if gains[idx] <= 1e-12:
                break
            x[idx] = -x[idx]
        val = cut_value(W, x)
        if val > best_val:
            best_val = val
            best_x = x.copy()
    return best_val, best_x

def maxcut_gw_sdp(W: np.ndarray, rank: int = 8, iters: int = 180, n_rounds: int = 32, seed: int = 0) -> dict:
    """Burer-Monteiro oblique-manifold GW-SDP with exact Euclidean grad -0.5*W@V and backtracking."""
    n = W.shape[0]
    if n <= 1:
        return {"best_val": 0.0, "best_x": np.ones(n), "sdp_val": 0.0, "single_round_val": 0.0}
    rng = np.random.default_rng(seed)
    V = rng.normal(size=(n, rank))
    V /= np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)
    sumW = float(np.sum(W))

    def sdp_obj(mat: np.ndarray) -> float:
        return 0.25 * (sumW - float(np.sum(mat * (W @ mat))))

    row_max = float(np.max(np.sum(np.abs(W), axis=1)))
    lr = 2.0 / max(row_max, 1.0)
    cur_obj = sdp_obj(V)

    for _ in range(iters):
        # Exact Euclidean gradient of sdp_obj w.r.t. V is -0.5 * W @ V
        grad = -0.5 * (W @ V)
        # Riemannian tangent projection onto oblique manifold
        rgrad = grad - np.sum(grad * V, axis=1, keepdims=True) * V
        gnorm = float(np.linalg.norm(rgrad))
        if gnorm < 1e-6:
            break
        step = lr
        accepted = False
        for _bt in range(8):
            V_new = V + step * rgrad
            V_new /= np.maximum(np.linalg.norm(V_new, axis=1, keepdims=True), 1e-12)
            new_obj = sdp_obj(V_new)
            if new_obj >= cur_obj - 1e-12:
                V = V_new
                cur_obj = new_obj
                lr = min(step * 1.25, 4.0 / max(row_max, 1.0))
                accepted = True
                break
            step *= 0.5
        if not accepted:
            break

    best_val = -1e18
    best_x = np.ones(n, dtype=float)
    first_val = 0.0
    for r in range(n_rounds):
        g = rng.normal(size=rank)
        x = np.where(V @ g >= 0.0, 1.0, -1.0)
        val = cut_value(W, x)
        if r == 0:
            first_val = val
        if val > best_val:
            best_val = val
            best_x = x
    return {"best_val": best_val, "best_x": best_x, "sdp_val": cur_obj, "single_round_val": first_val}
