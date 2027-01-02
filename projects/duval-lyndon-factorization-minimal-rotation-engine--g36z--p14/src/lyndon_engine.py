from typing import List

def _ensure_str(s: str):
    if not isinstance(s, str):
        raise TypeError(f"Expected str, got {type(s).__name__}")

def duval_lyndon_factorization(s: str) -> List[str]:
    _ensure_str(s)
    n = len(s)
    res: List[str] = []
    i = 0
    while i < n:
        j = i + 1; k = i
        while j < n and s[k] <= s[j]:
            if s[k] < s[j]: k = i
            else: k += 1
            j += 1
        while i <= k:
            res.append(s[i : i + j - k])
            i += j - k
    return res

def is_lyndon(w: str) -> bool:
    _ensure_str(w)
    if not w: return False
    return all(w < w[i:] for i in range(1, len(w)))

def minimal_rotation_index(s: str) -> int:
    _ensure_str(s)
    n = len(s)
    if n <= 1: return 0
    ss = s + s
    f = [-1] * (2 * n)
    k = 0
    for j in range(1, 2 * n):
        sj = ss[j]
        i = f[j - k - 1]
        while i != -1 and sj != ss[k + i + 1]:
            if sj < ss[k + i + 1]: k = j - i - 1
            i = f[i]
        if sj != ss[k + i + 1]:
            if sj < ss[k]: k = j
            f[j - k] = -1
        else:
            f[j - k] = i + 1
    return k % n

def minimal_rotation(s: str) -> str:
    idx = minimal_rotation_index(s)
    return s[idx:] + s[:idx]

def verify_lyndon_factors(s: str, factors: List[str]) -> bool:
    _ensure_str(s)
    if not all(isinstance(w, str) for w in factors): return False
    if "".join(factors) != s: return False
    if not all(is_lyndon(w) for w in factors): return False
    return all(factors[i] >= factors[i + 1] for i in range(len(factors) - 1))
