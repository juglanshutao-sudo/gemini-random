"""Sparse Matrix-Vector Multiplication (SpMV) across CSR, CSC, COO, and ELLPACK storage formats."""

from __future__ import annotations
from typing import Sequence


class COOMatrix:
    def __init__(self, nrows: int, ncols: int, triplets: Sequence[tuple[int, int, float]]):
        if nrows <= 0 or ncols <= 0:
            raise ValueError("Dimensions must be positive.")
        self.nrows = nrows
        self.ncols = ncols
        self.rows = [r for r, _, _ in triplets]
        self.cols = [c for _, c, _ in triplets]
        self.vals = [float(v) for _, _, v in triplets]

    def spmv(self, x: Sequence[float]) -> list[float]:
        if len(x) != self.ncols:
            raise ValueError("Vector length mismatch.")
        y = [0.0] * self.nrows
        rows, cols, vals = self.rows, self.cols, self.vals
        for idx in range(len(vals)):
            y[rows[idx]] += vals[idx] * x[cols[idx]]
        return y

    def mem_entries(self) -> int:
        return 3 * len(self.vals)


class CSRMatrix:
    def __init__(self, nrows: int, ncols: int, triplets: Sequence[tuple[int, int, float]]):
        if nrows <= 0 or ncols <= 0:
            raise ValueError("Dimensions must be positive.")
        self.nrows = nrows
        self.ncols = ncols
        buckets: list[list[tuple[int, float]]] = [[] for _ in range(nrows)]
        for r, c, v in triplets:
            buckets[r].append((c, float(v)))
        indptr = [0]
        indices = []
        data = []
        for b in buckets:
            b.sort(key=lambda t: t[0])
            for c, v in b:
                indices.append(c)
                data.append(v)
            indptr.append(len(data))
        self.indptr = indptr
        self.indices = indices
        self.data = data

    def spmv(self, x: Sequence[float]) -> list[float]:
        if len(x) != self.ncols:
            raise ValueError("Vector length mismatch.")
        y = [0.0] * self.nrows
        indptr, indices, data = self.indptr, self.indices, self.data
        for r in range(self.nrows):
            acc = 0.0
            for k in range(indptr[r], indptr[r + 1]):
                acc += data[k] * x[indices[k]]
            y[r] = acc
        return y

    def mem_entries(self) -> int:
        return len(self.indptr) + len(self.indices) + len(self.data)


class CSCMatrix:
    def __init__(self, nrows: int, ncols: int, triplets: Sequence[tuple[int, int, float]]):
        if nrows <= 0 or ncols <= 0:
            raise ValueError("Dimensions must be positive.")
        self.nrows = nrows
        self.ncols = ncols
        buckets: list[list[tuple[int, float]]] = [[] for _ in range(ncols)]
        for r, c, v in triplets:
            buckets[c].append((r, float(v)))
        indptr = [0]
        indices = []
        data = []
        for b in buckets:
            b.sort(key=lambda t: t[0])
            for r, v in b:
                indices.append(r)
                data.append(v)
            indptr.append(len(data))
        self.indptr = indptr
        self.indices = indices
        self.data = data

    def spmv(self, x: Sequence[float]) -> list[float]:
        if len(x) != self.ncols:
            raise ValueError("Vector length mismatch.")
        y = [0.0] * self.nrows
        indptr, indices, data = self.indptr, self.indices, self.data
        for c in range(self.ncols):
            xc = x[c]
            if xc == 0.0:
                continue
            for k in range(indptr[c], indptr[c + 1]):
                y[indices[k]] += data[k] * xc
        return y

    def mem_entries(self) -> int:
        return len(self.indptr) + len(self.indices) + len(self.data)


class ELLPACKMatrix:
    def __init__(self, nrows: int, ncols: int, triplets: Sequence[tuple[int, int, float]]):
        if nrows <= 0 or ncols <= 0:
            raise ValueError("Dimensions must be positive.")
        self.nrows = nrows
        self.ncols = ncols
        buckets: list[list[tuple[int, float]]] = [[] for _ in range(nrows)]
        for r, c, v in triplets:
            buckets[r].append((c, float(v)))
        k_max = max((len(b) for b in buckets), default=0)
        self.k_max = k_max
        col_idx = [0] * (nrows * k_max)
        vals = [0.0] * (nrows * k_max)
        for r, b in enumerate(buckets):
            base = r * k_max
            for j, (c, v) in enumerate(b):
                col_idx[base + j] = c
                vals[base + j] = v
        self.col_idx = col_idx
        self.vals = vals

    def spmv(self, x: Sequence[float]) -> list[float]:
        if len(x) != self.ncols:
            raise ValueError("Vector length mismatch.")
        y = [0.0] * self.nrows
        k_max = self.k_max
        if k_max == 0:
            return y
        col_idx, vals = self.col_idx, self.vals
        for r in range(self.nrows):
            base = r * k_max
            acc = 0.0
            for j in range(base, base + k_max):
                v = vals[j]
                if v != 0.0:
                    acc += v * x[col_idx[j]]
            y[r] = acc
        return y

    def mem_entries(self) -> int:
        return 2 * self.nrows * self.k_max
