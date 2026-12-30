"""1D Bin Packing V2: Next-Fit, Harmonic-k, First-Fit, FFD, BFD, Exact ILP (HiGHS MILP), L1 & L2 Lower Bounds."""
import math
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds

def _validate_items(items: list[float], cap: float) -> None:
    if cap <= 0:
        raise ValueError("Bin capacity must be positive")
    for w in items:
        if w < 0 or w > cap + 1e-12:
            raise ValueError(f"Item size {w} outside [0, {cap}]")

def generate_items(dist: str, n: int, seed: int) -> list[float]:
    rng = np.random.default_rng(seed)
    if dist == "uniform":
        return rng.uniform(0.05, 0.95, size=n).tolist()
    if dist == "bimodal":
        a = rng.uniform(0.55, 0.85, size=n // 2)
        b = rng.uniform(0.10, 0.35, size=n - n // 2)
        arr = np.concatenate([a, b])
        rng.shuffle(arr)
        return arr.tolist()
    if dist == "hard_triplets":
        # Exact 3-item bins summing to 1.0 (true hard triplet benchmark)
        k = max(1, n // 3)
        items = []
        for _ in range(k):
            x = float(rng.uniform(0.25, 0.42))
            y = float(rng.uniform(0.25, min(0.45, 0.74 - x)))
            z = round(1.0 - x - y, 6)
            items.extend([x, y, z])
        rng.shuffle(items)
        return items[:n]
    # ffd_bfd_sep: items clustering near 1/2, 1/3, 1/4, 1/6 to expose FFD vs BFD tie-breaking differences
    return rng.choice([0.51, 0.49, 0.34, 0.33, 0.26, 0.24, 0.17, 0.15], size=n).tolist()

def lower_bound_l1(items: list[float], cap: float = 1.0) -> int:
    _validate_items(items, cap)
    return max(1, int(math.ceil(sum(items) / cap - 1e-12))) if items else 0

def lower_bound_l2(items: list[float], cap: float = 1.0) -> int:
    """Martello-Toth L2 lower bound: max over alpha in (0, C/2] of |N1| + |N2| + max(0, ceil((sum(N3) - free_N2)/C))."""
    _validate_items(items, cap)
    if not items:
        return 0
    best = lower_bound_l1(items, cap)
    s_items = sorted(items, reverse=True)
    # Candidate thresholds alpha = w_i for w_i <= cap/2
    alphas = sorted(set([w for w in s_items if w <= cap / 2.0] + [cap / 2.0 - 1e-9]))
    for alpha in alphas:
        n1 = [w for w in s_items if w > cap - alpha]
        n2 = [w for w in s_items if cap / 2.0 < w <= cap - alpha]
        n3 = [w for w in s_items if alpha <= w <= cap / 2.0]
        free_n2 = len(n2) * cap - sum(n2)
        extra = max(0, int(math.ceil((sum(n3) - free_n2) / cap - 1e-12)))
        best = max(best, len(n1) + len(n2) + extra)
    return best

def pack_next_fit(items: list[float], cap: float = 1.0) -> int:
    _validate_items(items, cap)
    if not items:
        return 0
    bins, rem = 1, cap
    for w in items:
        if w <= rem + 1e-12:
            rem -= w
        else:
            bins += 1
            rem = cap - w
    return bins

def pack_first_fit(items: list[float], cap: float = 1.0) -> int:
    _validate_items(items, cap)
    rem: list[float] = []
    for w in items:
        placed = False
        for i in range(len(rem)):
            if w <= rem[i] + 1e-12:
                rem[i] -= w
                placed = True
                break
        if not placed:
            rem.append(cap - w)
    return len(rem)

def pack_ffd(items: list[float], cap: float = 1.0) -> int:
    return pack_first_fit(sorted(items, reverse=True), cap=cap)

def pack_bfd(items: list[float], cap: float = 1.0) -> int:
    _validate_items(items, cap)
    rem: list[float] = []
    for w in sorted(items, reverse=True):
        best_i, best_rem = -1, cap + 1.0
        for i, r in enumerate(rem):
            if w <= r + 1e-12 and r - w < best_rem:
                best_rem = r - w
                best_i = i
        if best_i >= 0:
            rem[best_i] -= w
        else:
            rem.append(cap - w)
    return len(rem)

def pack_harmonic_k(items: list[float], k: int = 10, cap: float = 1.0) -> int:
    _validate_items(items, cap)
    open_bins: dict[int, float] = {}
    closed = 0
    for w in items:
        x = w / cap
        # Lee & Lee (1985) half-open classes I_j = (1/(j+1), 1/j]
        cls = k
        for j in range(1, k):
            if x > 1.0 / (j + 1) + 1e-12:
                cls = j
                break
        rem = open_bins.get(cls, -1.0)
        if rem >= w - 1e-12:
            open_bins[cls] = rem - w
        else:
            if cls in open_bins:
                closed += 1
            open_bins[cls] = cap - w
    return closed + len(open_bins)

def pack_ilp_exact(items: list[float], cap: float = 1.0, time_limit: float = 1.5) -> dict:
    """Exact 1D Bin Packing via Kantorovich MILP (HiGHS) with FFD upper bound and symmetry-breaking y_j >= y_{j+1}."""
    _validate_items(items, cap)
    n = len(items)
    if n == 0:
        return {"bins": 0, "optimal": True}
    ub = pack_ffd(items, cap=cap)
    lb = lower_bound_l2(items, cap=cap)
    if ub == lb:
        return {"bins": ub, "optimal": True}
    # Variables: y_0..y_{ub-1} (bin used), x_{i,j} (item i in bin j)
    n_vars = ub + n * ub
    c = np.zeros(n_vars)
    c[:ub] = 1.0
    integrality = np.ones(n_vars)
    bounds = Bounds(np.zeros(n_vars), np.ones(n_vars))

    rows, lb_c, ub_c = [], [], []
    # 1. Each item assigned to exactly 1 bin
    for i in range(n):
        row = np.zeros(n_vars)
        for j in range(ub):
            row[ub + i * ub + j] = 1.0
        rows.append(row); lb_c.append(1.0); ub_c.append(1.0)
    # 2. Capacity constraint: sum_i w_i x_{i,j} - cap * y_j <= 0
    for j in range(ub):
        row = np.zeros(n_vars)
        row[j] = -cap
        for i in range(n):
            row[ub + i * ub + j] = items[i]
        rows.append(row); lb_c.append(-np.inf); ub_c.append(0.0)
    # 3. Symmetry breaking: y_j >= y_{j+1} => y_{j+1} - y_j <= 0
    for j in range(ub - 1):
        row = np.zeros(n_vars)
        row[j] = -1.0
        row[j + 1] = 1.0
        rows.append(row); lb_c.append(-np.inf); ub_c.append(0.0)

    res = milp(c=c, integrality=integrality, bounds=bounds,
               constraints=LinearConstraint(np.array(rows), lb_c, ub_c),
               options={"time_limit": time_limit})
    if res.success and res.fun is not None:
        return {"bins": int(round(res.fun)), "optimal": True}
    return {"bins": ub, "optimal": False}
