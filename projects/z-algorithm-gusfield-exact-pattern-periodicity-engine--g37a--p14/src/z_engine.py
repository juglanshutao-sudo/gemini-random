from typing import List

_SENTINEL = object()


def _require_str(val, name: str):
    if not isinstance(val, str):
        raise TypeError(f"{name} must be str, got {type(val).__name__}")


def z_array(s: str) -> List[int]:
    _require_str(s, "s")
    n = len(s)
    if n == 0:
        return []
    z = [0] * n
    z[0] = n
    l = r = 0
    for i in range(1, n):
        if i <= r:
            z[i] = min(r - i + 1, z[i - l])
        while i + z[i] < n and s[z[i]] == s[i + z[i]]:
            z[i] += 1
        if i + z[i] - 1 > r:
            l, r = i, i + z[i] - 1
    return z


def find_all_occurrences(text: str, pattern: str) -> List[int]:
    _require_str(text, "text")
    _require_str(pattern, "pattern")
    if not pattern:
        return list(range(len(text) + 1))
    seq = list(pattern) + [_SENTINEL] + list(text)
    n = len(seq)
    z = [0] * n
    l = r = 0
    for i in range(1, n):
        if i <= r:
            z[i] = min(r - i + 1, z[i - l])
        while i + z[i] < n and seq[z[i]] == seq[i + z[i]]:
            z[i] += 1
        if i + z[i] - 1 > r:
            l, r = i, i + z[i] - 1
    m = len(pattern)
    return [i - m - 1 for i in range(m + 1, n) if z[i] == m]


def minimal_period(s: str) -> int:
    _require_str(s, "s")
    n = len(s)
    if n == 0:
        return 0
    z = z_array(s)
    for p in range(1, n):
        if p + z[p] == n:
            return p
    return n


def borders(s: str) -> List[int]:
    _require_str(s, "s")
    n = len(s)
    z = z_array(s)
    return [n - i for i in range(n - 1, 0, -1) if i + z[i] == n]
