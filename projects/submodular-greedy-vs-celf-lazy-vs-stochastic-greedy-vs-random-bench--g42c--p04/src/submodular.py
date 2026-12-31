import heapq
import math
import numpy as np


def make_facility_location(n: int, dim: int = 4, seed: int = 0) -> np.ndarray:
    """Build n x n RBF similarity matrix S_ij = exp(-||x_i - x_j||^2 / (2 sigma^2))."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 5:
        raise ValueError("n must be >= 5")
    rng = np.random.default_rng(seed)
    X = rng.normal(0.0, 1.0, size=(n, dim))
    diff = X[:, None, :] - X[None, :, :]
    dist2 = np.sum(diff * diff, axis=2)
    sigma2 = float(np.median(dist2)) + 1e-6
    return np.exp(-dist2 / (2.0 * sigma2))


def facility_value(S: np.ndarray, selected: list[int]) -> float:
    if not selected:
        return 0.0
    return float(np.sum(np.max(S[selected, :], axis=0)))


def standard_greedy(S: np.ndarray, k: int) -> tuple[list[int], float, int]:
    """Nemhauser-Wolsey-Fisher standard greedy: O(n * k) oracle calls."""
    n = S.shape[0]
    cur_max = np.zeros(n, dtype=np.float64)
    chosen: list[int] = []
    used = np.zeros(n, dtype=bool)
    evals = 0
    for _ in range(k):
        best_i = -1
        best_gain = -1.0
        for i in range(n):
            if used[i]:
                continue
            evals += 1
            gain = float(np.sum(np.maximum(cur_max, S[i]) - cur_max))
            if gain > best_gain:
                best_gain = gain
                best_i = i
        used[best_i] = True
        chosen.append(best_i)
        cur_max = np.maximum(cur_max, S[best_i])
    return chosen, float(np.sum(cur_max)), evals


def celf_lazy_greedy(S: np.ndarray, k: int) -> tuple[list[int], float, int]:
    """Minoux / Leskovec CELF Lazy Greedy exploiting submodular diminishing returns."""
    n = S.shape[0]
    cur_max = np.zeros(n, dtype=np.float64)
    evals = 0
    heap: list[tuple[float, int, int]] = []
    for i in range(n):
        evals += 1
        g = float(np.sum(S[i]))
        heap.append((-g, 0, i))
    heapq.heapify(heap)

    chosen: list[int] = []
    for step in range(1, k + 1):
        while True:
            neg_g, last_step, idx = heapq.heappop(heap)
            if last_step == step:
                chosen.append(idx)
                cur_max = np.maximum(cur_max, S[idx])
                break
            evals += 1
            true_g = float(np.sum(np.maximum(cur_max, S[idx]) - cur_max))
            if not heap or true_g >= -heap[0][0]:
                chosen.append(idx)
                cur_max = np.maximum(cur_max, S[idx])
                break
            heapq.heappush(heap, (-true_g, step, idx))
    return chosen, float(np.sum(cur_max)), evals


def stochastic_greedy(S: np.ndarray, k: int, eps: float = 0.05, seed: int = 0) -> tuple[list[int], float, int]:
    """Mirzasoleiman et al. Lazier-Than-Lazy Stochastic Greedy: O(n log(1/eps)) oracle calls."""
    n = S.shape[0]
    rng = np.random.default_rng(seed)
    cur_max = np.zeros(n, dtype=np.float64)
    chosen: list[int] = []
    avail = list(range(n))
    evals = 0
    sample_sz = max(1, int(math.ceil((n / max(1, k)) * math.log(1.0 / eps))))
    for _ in range(k):
        m = min(len(avail), sample_sz)
        cand_idx = rng.choice(len(avail), size=m, replace=False)
        best_pos = -1
        best_gain = -1.0
        for pos in cand_idx:
            i = avail[int(pos)]
            evals += 1
            gain = float(np.sum(np.maximum(cur_max, S[i]) - cur_max))
            if gain > best_gain:
                best_gain = gain
                best_pos = int(pos)
        pick = avail.pop(best_pos)
        chosen.append(pick)
        cur_max = np.maximum(cur_max, S[pick])
    return chosen, float(np.sum(cur_max)), evals


def random_subset(S: np.ndarray, k: int, seed: int = 0) -> tuple[list[int], float, int]:
    rng = np.random.default_rng(seed)
    chosen = [int(x) for x in rng.choice(S.shape[0], size=k, replace=False)]
    return chosen, facility_value(S, chosen), 1
