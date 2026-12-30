"""Edit Distance V2: Wagner-Fischer, Myers Bit-Parallel, Hirschberg (Align), Ukkonen Banded (flat array)."""
import numpy as np

def make_pair(n: int, edit_rate: float, seed: int) -> tuple[str, str]:
    rng = np.random.default_rng(seed)
    alphabet = list("ACGT")
    a = list(rng.choice(alphabet, size=n))
    b = []
    for ch in a:
        r = rng.random()
        if r < edit_rate * 0.4:
            b.append(rng.choice(alphabet))
        elif r < edit_rate * 0.7:
            continue
        elif r < edit_rate:
            b.append(rng.choice(alphabet))
            b.append(ch)
        else:
            b.append(ch)
    return "".join(a), "".join(b)

def wagner_fischer_full(a: str, b: str) -> int:
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        ai = a[i - 1]
        row = dp[i]
        prev = dp[i - 1]
        for j in range(1, m + 1):
            cost = 0 if ai == b[j - 1] else 1
            v = prev[j] + 1
            ins = row[j - 1] + 1
            sub = prev[j - 1] + cost
            row[j] = v if v < ins and v < sub else (ins if ins < sub else sub)
    return dp[n][m]

def myers_bit_parallel(a: str, b: str) -> int:
    """Myers (1999) bit-parallel Levenshtein distance using Python arbitrary-precision bitvectors."""
    n, m = len(a), len(b)
    if n == 0:
        return m
    if m == 0:
        return n
    if a == b:
        return 0
    # Ensure pattern length m is used for bitmasks
    peq: dict[str, int] = {}
    for i, ch in enumerate(b):
        peq[ch] = peq.get(ch, 0) | (1 << i)
    mask_all = (1 << m) - 1
    top_bit = 1 << (m - 1)
    pv = mask_all
    mv = 0
    score = m
    for ch in a:
        eq = peq.get(ch, 0)
        xv = eq | mv
        xh = (((eq & pv) + pv) ^ pv) | eq
        ph = mv | (~(xh | pv) & mask_all)
        mh = pv & xh
        if ph & top_bit:
            score += 1
        elif mh & top_bit:
            score -= 1
        ph = ((ph << 1) | 1) & mask_all
        mh = (mh << 1) & mask_all
        pv = mh | (~(xv | ph) & mask_all)
        mv = ph & xv
    return score

def _last_row(a: str, b: str) -> list[int]:
    m = len(b)
    prev = list(range(m + 1))
    for i, ai in enumerate(a, 1):
        cur = [i] + [0] * m
        for j in range(1, m + 1):
            cost = 0 if ai == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev

def hirschberg_align(a: str, b: str) -> tuple[int, str, str]:
    n, m = len(a), len(b)
    if n == 0:
        return m, "-" * m, b
    if m == 0:
        return n, a, "-" * n
    if n == 1:
        if a[0] in b:
            k = b.index(a[0])
            return m - 1, "-" * k + a + "-" * (m - k - 1), b
        return m, a + "-" * (m - 1), b
    mid = n // 2
    left = _last_row(a[:mid], b)
    right = _last_row(a[mid:][::-1], b[::-1])[::-1]
    split = min(range(m + 1), key=lambda j: left[j] + right[j])
    d1, a1, b1 = hirschberg_align(a[:mid], b[:split])
    d2, a2, b2 = hirschberg_align(a[mid:], b[split:])
    return d1 + d2, a1 + a2, b1 + b2

def ukkonen_banded(a: str, b: str) -> int:
    """Ukkonen banded DP with offset-shifted flat arrays (no dict hashing in inner loop)."""
    n, m = len(a), len(b)
    if n == 0:
        return m
    if m == 0:
        return n
    if a == b:
        return 0
    diff = abs(n - m)
    band = max(4, diff)
    INF = n + m + 1
    while True:
        prev = [INF] * (m + 1)
        lim0 = min(m, band)
        for j in range(lim0 + 1):
            prev[j] = j
        for i in range(1, n + 1):
            lo = max(0, i - band)
            hi = min(m, i + band)
            cur = [INF] * (m + 1)
            if lo == 0:
                cur[0] = i
            ai = a[i - 1]
            j_start = 1 if lo == 0 else lo
            for j in range(j_start, hi + 1):
                cost = 0 if ai == b[j - 1] else 1
                v = prev[j] + 1
                ins = cur[j - 1] + 1
                sub = prev[j - 1] + cost
                cur[j] = v if v < ins and v < sub else (ins if ins < sub else sub)
            prev = cur
        d = prev[m]
        if d <= band or band >= max(n, m):
            return d
        band = min(max(n, m), band * 2)
