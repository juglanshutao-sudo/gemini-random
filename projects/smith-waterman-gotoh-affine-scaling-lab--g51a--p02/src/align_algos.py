"""Local biological sequence alignment: Gotoh Affine-Gap SW, Linear-Gap SW, Banded Gotoh, and X-Drop Heuristic."""

from __future__ import annotations

NEG_INF = -10**12


def _validate_seqs(a: str, b: str) -> None:
    if not isinstance(a, str) or not isinstance(b, str):
        raise TypeError("Sequences must be strings.")


def sw_linear_gap(a: str, b: str, match: int = 2, mismatch: int = -1, gap: int = -2) -> int:
    """Classic Smith-Waterman O(nm) local alignment with linear gap penalty."""
    _validate_seqs(a, b)
    n, m = len(a), len(b)
    if n == 0 or m == 0:
        return 0
    prev = [0] * (m + 1)
    best = 0
    for i in range(1, n + 1):
        ai = a[i - 1]
        curr = [0] * (m + 1)
        left = 0
        for j in range(1, m + 1):
            diag = prev[j - 1] + (match if ai == b[j - 1] else mismatch)
            up = prev[j] + gap
            lf = left + gap
            val = diag if diag > up else up
            if lf > val:
                val = lf
            if val < 0:
                val = 0
            curr[j] = val
            left = val
            if val > best:
                best = val
        prev = curr
    return best


def sw_gotoh_affine(a: str, b: str, match: int = 2, mismatch: int = -1, gap_open: int = -3, gap_ext: int = -1) -> int:
    """Exact Gotoh O(nm) local alignment with affine gap penalty (open + k*ext)."""
    _validate_seqs(a, b)
    n, m = len(a), len(b)
    if n == 0 or m == 0:
        return 0
    H_prev = [0] * (m + 1)
    E_prev = [NEG_INF] * (m + 1)
    best = 0
    open_ext = gap_open + gap_ext
    for i in range(1, n + 1):
        ai = a[i - 1]
        H_curr = [0] * (m + 1)
        E_curr = [NEG_INF] * (m + 1)
        F_val = NEG_INF
        for j in range(1, m + 1):
            # Vertical gap (deletion in b)
            e1 = E_prev[j] + gap_ext
            e2 = H_prev[j] + open_ext
            e_val = e1 if e1 > e2 else e2
            E_curr[j] = e_val
            # Horizontal gap (insertion in b)
            f1 = F_val + gap_ext
            f2 = H_curr[j - 1] + open_ext
            F_val = f1 if f1 > f2 else f2
            # Match/mismatch
            diag = H_prev[j - 1] + (match if ai == b[j - 1] else mismatch)
            h_val = diag if diag > e_val else e_val
            if F_val > h_val:
                h_val = F_val
            if h_val < 0:
                h_val = 0
            H_curr[j] = h_val
            if h_val > best:
                best = h_val
        H_prev = H_curr
        E_prev = E_curr
    return best


def sw_gotoh_banded(a: str, b: str, band: int = 16, match: int = 2, mismatch: int = -1, gap_open: int = -3, gap_ext: int = -1) -> int:
    """Banded Gotoh O(n * band) restricting alignment to |i - j| <= band."""
    _validate_seqs(a, b)
    if band < 0:
        raise ValueError("band must be >= 0.")
    n, m = len(a), len(b)
    if n == 0 or m == 0:
        return 0
    H_prev = [0] * (m + 1)
    E_prev = [NEG_INF] * (m + 1)
    best = 0
    open_ext = gap_open + gap_ext
    for i in range(1, n + 1):
        ai = a[i - 1]
        j_lo = max(1, i - band)
        j_hi = min(m, i + band)
        H_curr = [0] * (m + 1)
        E_curr = [NEG_INF] * (m + 1)
        F_val = NEG_INF
        for j in range(j_lo, j_hi + 1):
            e1 = E_prev[j] + gap_ext
            e2 = H_prev[j] + open_ext
            e_val = e1 if e1 > e2 else e2
            E_curr[j] = e_val
            f1 = F_val + gap_ext
            f2 = H_curr[j - 1] + open_ext if j > j_lo else NEG_INF
            F_val = f1 if f1 > f2 else f2
            diag = H_prev[j - 1] + (match if ai == b[j - 1] else mismatch)
            h_val = diag if diag > e_val else e_val
            if F_val > h_val:
                h_val = F_val
            if h_val < 0:
                h_val = 0
            H_curr[j] = h_val
            if h_val > best:
                best = h_val
        H_prev = H_curr
        E_prev = E_curr
    return best


def sw_gotoh_xdrop(a: str, b: str, xdrop: int = 18, match: int = 2, mismatch: int = -1, gap_open: int = -3, gap_ext: int = -1) -> int:
    """Anti-diagonal/row-pruned X-drop Gotoh heuristic: prunes cells > xdrop below row/global peak."""
    _validate_seqs(a, b)
    if xdrop < 0:
        raise ValueError("xdrop must be >= 0.")
    n, m = len(a), len(b)
    if n == 0 or m == 0:
        return 0
    H_prev = [0] * (m + 1)
    E_prev = [NEG_INF] * (m + 1)
    best = 0
    open_ext = gap_open + gap_ext
    j_lo, j_hi = 1, m
    for i in range(1, n + 1):
        ai = a[i - 1]
        H_curr = [0] * (m + 1)
        E_curr = [NEG_INF] * (m + 1)
        F_val = NEG_INF
        new_lo = m + 1
        new_hi = 0
        thresh = best - xdrop
        for j in range(j_lo, j_hi + 1):
            e1 = E_prev[j] + gap_ext
            e2 = H_prev[j] + open_ext
            e_val = e1 if e1 > e2 else e2
            E_curr[j] = e_val
            f1 = F_val + gap_ext
            f2 = H_curr[j - 1] + open_ext if j > j_lo else NEG_INF
            F_val = f1 if f1 > f2 else f2
            diag = H_prev[j - 1] + (match if ai == b[j - 1] else mismatch)
            h_val = diag if diag > e_val else e_val
            if F_val > h_val:
                h_val = F_val
            if h_val < 0:
                h_val = 0
            H_curr[j] = h_val
            if h_val > best:
                best = h_val
                thresh = best - xdrop
            if h_val >= thresh:
                if j < new_lo:
                    new_lo = j
                if j > new_hi:
                    new_hi = j
        H_prev = H_curr
        E_prev = E_curr
        if new_lo <= new_hi:
            j_lo = max(1, new_lo - 2)
            j_hi = min(m, new_hi + 4)
        else:
            break
    return best
