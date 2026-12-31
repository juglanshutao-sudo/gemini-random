import heapq
import math
import numpy as np


def make_facility_location_matrix(n: int, dim: int = 8, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    centers = rng.normal(0.0, 2.0, size=(5, dim))
    pts = np.vstack([
        centers[i % 5] + rng.normal(0.0, 0.7, size=(n // 5 + (1 if i < n % 5 else 0), dim))
        for i in range(5)
    ])[:n]
    diff = pts[:, None, :] - pts[None, :, :]
    dist2 = np.sum(diff * diff, axis=-1)
    return np.exp(-0.25 * dist2)


def _validate_k(n: int, k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or not (0 <= k <= n):
        raise ValueError(f"k must be an integer in [0, {n}]")


def evaluate_facility(S: np.ndarray, subset: list[int]) -> float:
    if not subset:
        return 0.0
    return float(np.sum(np.max(S[:, subset], axis=1)))


def standard_greedy(S: np.ndarray, k: int) -> tuple[list[int], float, int]:
    n = S.shape[0]
    _validate_k(n, k)
    if k == 0:
        return [], 0.0, 0
    selected: list[int] = []
    chosen = np.zeros(n, dtype=bool)
    cur_max = np.zeros(n, dtype=np.float64)
    cur_val = 0.0
    evals = 0
    for _ in range(k):
        best_u = -1
        best_gain = -1.0
        for u in range(n):
            if chosen[u]:
                continue
            evals += 1
            gain = float(np.sum(np.maximum(cur_max, S[:, u]))) - cur_val
            if gain > best_gain:
                best_gain = gain
                best_u = u
        selected.append(best_u)
        chosen[best_u] = True
        cur_max = np.maximum(cur_max, S[:, best_u])
        cur_val += best_gain
    return selected, cur_val, evals


def celf_lazy_greedy(S: np.ndarray, k: int) -> tuple[list[int], float, int]:
    n = S.shape[0]
    _validate_k(n, k)
    if k == 0:
        return [], 0.0, 0
    cur_max = np.zeros(n, dtype=np.float64)
    cur_val = 0.0
    evals = 0
    heap = []
    for u in range(n):
        evals += 1
        g = float(np.sum(S[:, u]))
        heapq.heappush(heap, (-g, u, 0))
    selected: list[int] = []
    for step in range(1, k + 1):
        while True:
            neg_g, u, last_step = heapq.heappop(heap)
            if last_step == step:
                selected.append(u)
                cur_max = np.maximum(cur_max, S[:, u])
                cur_val += -neg_g
                break
            evals += 1
            g = float(np.sum(np.maximum(cur_max, S[:, u]))) - cur_val
            heapq.heappush(heap, (-g, u, step))
    return selected, cur_val, evals


def stochastic_greedy(S: np.ndarray, k: int, eps: float = 0.05, seed: int = 0) -> tuple[list[int], float, int]:
    n = S.shape[0]
    _validate_k(n, k)
    if not (0.0 < eps < 1.0):
        raise ValueError("eps must be strictly in (0, 1)")
    if k == 0:
        return [], 0.0, 0
    rng = np.random.default_rng(seed)
    selected: list[int] = []
    remaining = list(range(n))
    cur_max = np.zeros(n, dtype=np.float64)
    cur_val = 0.0
    evals = 0
    sample_size = max(1, int(math.ceil((n / float(k)) * math.log(1.0 / eps))))
    for _ in range(k):
        m = min(sample_size, len(remaining))
        cand_idx = rng.choice(len(remaining), size=m, replace=False)
        best_pos = -1
        best_gain = -1.0
        for pos in cand_idx:
            u = remaining[int(pos)]
            evals += 1
            gain = float(np.sum(np.maximum(cur_max, S[:, u]))) - cur_val
            if gain > best_gain:
                best_gain = gain
                best_pos = int(pos)
        best_u = remaining.pop(best_pos)
        selected.append(best_u)
        cur_max = np.maximum(cur_max, S[:, best_u])
        cur_val += best_gain
    return selected, cur_val, evals


def random_subset(S: np.ndarray, k: int, seed: int = 0) -> tuple[list[int], float, int]:
    n = S.shape[0]
    _validate_k(n, k)
    if k == 0:
        return [], 0.0, 0
    rng = np.random.default_rng(seed)
    subset = rng.choice(n, size=k, replace=False).tolist()
    return subset, evaluate_facility(S, subset), 1
