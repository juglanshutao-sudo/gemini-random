"""Morton (Z-Order) 2D bit-interleaving codec and spatial range-query locality metrics."""
from __future__ import annotations

from typing import List, Tuple


def _check_uint16(v: int, name: str) -> None:
    if isinstance(v, bool) or not isinstance(v, int) or v < 0 or v > 0xFFFF:
        raise ValueError(f"{name} must be an integer in [0, 65535]")


def morton_encode(x: int, y: int) -> int:
    """Interleave 16-bit x (even bits) and y (odd bits) into a 32-bit Morton Z-order code."""
    _check_uint16(x, "x")
    _check_uint16(y, "y")

    def part1by1(n: int) -> int:
        n = (n | (n << 8)) & 0x00FF00FF
        n = (n | (n << 4)) & 0x0F0F0F0F
        n = (n | (n << 2)) & 0x33333333
        n = (n | (n << 1)) & 0x55555555
        return n

    return part1by1(x) | (part1by1(y) << 1)


def morton_decode(code: int) -> Tuple[int, int]:
    """De-interleave a 32-bit Morton Z-order code back into (x, y)."""
    if isinstance(code, bool) or not isinstance(code, int) or code < 0 or code > 0xFFFFFFFF:
        raise ValueError("code must be an integer in [0, 2^32 - 1]")

    def compact1by1(n: int) -> int:
        n &= 0x55555555
        n = (n | (n >> 1)) & 0x33333333
        n = (n | (n >> 2)) & 0x0F0F0F0F
        n = (n | (n >> 4)) & 0x00FF00FF
        n = (n | (n >> 8)) & 0x0000FFFF
        return n

    return compact1by1(code), compact1by1(code >> 1)


def range_query_runs(order: int, x0: int, y0: int, x1: int, y1: int) -> dict:
    """Compare contiguous 1D index runs needed to cover box [x0..x1] x [y0..y1]
    under Morton Z-order vs Row-Major order on a 2^order x 2^order grid.
    """
    if isinstance(order, bool) or not isinstance(order, int) or order < 1 or order > 8:
        raise ValueError("order must be in [1, 8]")
    side = 1 << order
    if not (0 <= x0 <= x1 < side and 0 <= y0 <= y1 < side):
        raise ValueError("query box out of bounds")

    z_codes = sorted(morton_encode(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1))
    r_codes = sorted(y * side + x for y in range(y0, y1 + 1) for x in range(x0, x1 + 1))

    def count_runs(seq: List[int]) -> int:
        if not seq:
            return 0
        runs = 1
        for i in range(1, len(seq)):
            if seq[i] != seq[i - 1] + 1:
                runs += 1
        return runs

    return {
        "cells": len(z_codes),
        "morton_runs": count_runs(z_codes),
        "row_major_runs": count_runs(r_codes),
    }
