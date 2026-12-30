"""GF(2^8) Reed-Solomon Erasure Coding (V2: surviving shard length validation)."""
from __future__ import annotations
from typing import List, Optional

PRIM_POLY = 0x11D
EXP = [0] * 512
LOG = [0] * 256
_x = 1
for _i in range(255):
    EXP[_i] = _x
    LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= PRIM_POLY
for _i in range(255, 512):
    EXP[_i] = EXP[_i - 255]


def gf_mul(a: int, b: int) -> int:
    return 0 if (a == 0 or b == 0) else EXP[LOG[a] + LOG[b]]


def gf_inv(a: int) -> int:
    if a == 0:
        raise ZeroDivisionError("No inverse for 0 in GF(256)")
    return EXP[255 - LOG[a]]


def build_cauchy_matrix(k: int, m: int) -> List[List[int]]:
    if k < 1 or m < 1 or k + m > 256:
        raise ValueError("Require k>=1, m>=1, k+m<=256")
    mat: List[List[int]] = []
    for i in range(k):
        row = [0] * k
        row[i] = 1
        mat.append(row)
    for i in range(m):
        x_i = k + i
        mat.append([gf_inv(x_i ^ j) for j in range(k)])
    return mat


def _invert_gf256_matrix(mat: List[List[int]]) -> List[List[int]]:
    n = len(mat)
    aug = [row[:] + [1 if i == j else 0 for j in range(n)] for i, row in enumerate(mat)]
    for col in range(n):
        piv = next((r for r in range(col, n) if aug[r][col] != 0), -1)
        if piv == -1:
            raise ValueError("Singular matrix in GF(256)")
        aug[col], aug[piv] = aug[piv], aug[col]
        inv_p = gf_inv(aug[col][col])
        aug[col] = [gf_mul(v, inv_p) for v in aug[col]]
        for r in range(n):
            if r != col and aug[r][col] != 0:
                factor = aug[r][col]
                aug[r] = [aug[r][c] ^ gf_mul(factor, aug[col][c]) for c in range(2 * n)]
    return [row[n:] for row in aug]


def rs_encode(data_shards: List[bytes], m: int) -> List[bytes]:
    k = len(data_shards)
    if k == 0:
        raise ValueError("data_shards cannot be empty")
    shard_len = len(data_shards[0])
    if any(len(s) != shard_len for s in data_shards):
        raise ValueError("All data shards must have equal length")
    mat = build_cauchy_matrix(k, m)
    out = [bytes(s) for s in data_shards]
    for r in range(k, k + m):
        coeffs = mat[r]
        parity = bytearray(shard_len)
        for j in range(k):
            c = coeffs[j]
            if c == 0:
                continue
            src = data_shards[j]
            for b in range(shard_len):
                parity[b] ^= gf_mul(c, src[b])
        out.append(bytes(parity))
    return out


def rs_reconstruct(shards: List[Optional[bytes]], k: int, m: int) -> List[bytes]:
    if len(shards) != k + m:
        raise ValueError("len(shards) must equal k + m")
    avail = [i for i, s in enumerate(shards) if s is not None]
    if len(avail) < k:
        raise ValueError(f"Need at least {k} surviving shards, got {len(avail)}")
    chosen = avail[:k]
    shard_len = len(shards[chosen[0]])
    if any(len(shards[i]) != shard_len for i in chosen):
        raise ValueError("All surviving shards must have equal length")
    mat = build_cauchy_matrix(k, m)
    inv = _invert_gf256_matrix([mat[i] for i in chosen])
    recovered: List[bytes] = []
    for r in range(k):
        buf = bytearray(shard_len)
        for c_idx, s_idx in enumerate(chosen):
            coeff = inv[r][c_idx]
            if coeff == 0:
                continue
            src = shards[s_idx]
            for b in range(shard_len):
                buf[b] ^= gf_mul(coeff, src[b])
        recovered.append(bytes(buf))
    return recovered
