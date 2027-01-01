"""64-bit Bitboard Othello / Reversi engine with mobility + corner-weighted Alpha-Beta search."""

from __future__ import annotations

from typing import List, Optional, Tuple

FULL = (1 << 64) - 1
NOT_A = 0xFEFEFEFEFEFEFEFE
NOT_H = 0x7F7F7F7F7F7F7F7F
CORNERS = (1 << 0) | (1 << 7) | (1 << 56) | (1 << 63)

INITIAL_BLACK = (1 << 28) | (1 << 35)
INITIAL_WHITE = (1 << 27) | (1 << 36)

DIRS = (
    (1, NOT_A),
    (-1, NOT_H),
    (8, FULL),
    (-8, FULL),
    (9, NOT_A),
    (7, NOT_H),
    (-7, NOT_A),
    (-9, NOT_H),
)


def _shift(bb: int, d: int, mask: int) -> int:
    if d > 0:
        return ((bb << d) & FULL) & mask
    return (bb >> (-d)) & mask


def legal_moves_mask(me: int, opp: int) -> int:
    empty = FULL ^ (me | opp)
    moves = 0
    for d, mask in DIRS:
        t = _shift(me, d, mask) & opp
        for _ in range(5):
            t |= _shift(t, d, mask) & opp
        moves |= _shift(t, d, mask) & empty
    return moves


def mask_to_coords(mask: int) -> List[Tuple[int, int]]:
    out = []
    m = mask
    while m:
        lsb = m & -m
        idx = lsb.bit_length() - 1
        out.append((idx // 8, idx % 8))
        m ^= lsb
    return out


def apply_move(me: int, opp: int, sq: int) -> Tuple[int, int]:
    if isinstance(sq, bool) or not isinstance(sq, int) or not (0 <= sq < 64):
        raise ValueError("Square index must be in 0..63")
    bit = 1 << sq
    if (me | opp) & bit:
        raise ValueError("Square already occupied")
    flips = 0
    for d, mask in DIRS:
        ray = 0
        cur = _shift(bit, d, mask)
        while cur and (cur & opp):
            ray |= cur
            cur = _shift(cur, d, mask)
        if cur & me:
            flips |= ray
    if flips == 0:
        raise ValueError("Illegal Othello move (flips 0 discs)")
    return me | bit | flips, opp ^ flips


def evaluate(me: int, opp: int) -> int:
    my_c = (me & CORNERS).bit_count()
    op_c = (opp & CORNERS).bit_count()
    my_m = legal_moves_mask(me, opp).bit_count()
    op_m = legal_moves_mask(opp, me).bit_count()
    disc = me.bit_count() - opp.bit_count()
    return 25 * (my_c - op_c) + 4 * (my_m - op_m) + disc


def best_move(me: int, opp: int, depth: int = 3) -> Optional[int]:
    if isinstance(depth, bool) or not isinstance(depth, int) or depth < 1:
        raise ValueError("depth must be >= 1")
    moves = legal_moves_mask(me, opp)
    if moves == 0:
        return None

    def negamax(p1: int, p2: int, d: int, alpha: int, beta: int) -> int:
        m = legal_moves_mask(p1, p2)
        if d == 0:
            return evaluate(p1, p2)
        if m == 0:
            if legal_moves_mask(p2, p1) == 0:
                return (p1.bit_count() - p2.bit_count()) * 100
            return -negamax(p2, p1, d - 1, -beta, -alpha)
        best = -10**9
        while m:
            lsb = m & -m
            sq = lsb.bit_length() - 1
            m ^= lsb
            nm, no = apply_move(p1, p2, sq)
            val = -negamax(no, nm, d - 1, -beta, -alpha)
            if val > best:
                best = val
            if val > alpha:
                alpha = val
            if alpha >= beta:
                break
        return best

    best_sq = -1
    best_val = -10**9
    m = moves
    while m:
        lsb = m & -m
        sq = lsb.bit_length() - 1
        m ^= lsb
        nm, no = apply_move(me, opp, sq)
        val = -negamax(no, nm, depth - 1, -10**9, 10**9)
        if val > best_val:
            best_val = val
            best_sq = sq
    return best_sq
