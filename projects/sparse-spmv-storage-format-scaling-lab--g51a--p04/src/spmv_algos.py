"""Sparse Matrix-Vector Multiplication (SpMV) V2: CSR, CSC, COO, ELLPACK with bounds checks & duplicate coalescing."""

from __future__ import annotations
from typing import Sequence


def _validate_dims(nrows: int, ncols: int) -> None:
    if isinstance(nrows, bool) or isinstance(ncols, bool) or not isinstance(nrows, int) or not isinstance(ncols, int):
        raise TypeError("nrows and ncols must be integers (not bool).")
    if nrows <= 0 or ncols <= 0:
        raise ValueError("Dimensions must be positive.")


def _validate_triplets(nrows: int, ncols: int, triplets: Sequence[tuple[int, int, float]]) -> list[tuple[int, int, float]]:
    out = []
    for r, c, v in triplets:
        if isinstance(r, bool) or isinstance(c, bool) or not isinstance(r, int) or not isinstance(c, int):
            raise TypeError("Row and column indices must be integers (not bool).")
        if not (0 <= r < nrows and 0 <= c < ncols):
            raise IndexError(f"Triplet index ({r}, {c}) out of bounds for ({nrows}, {ncols}).")
        out.append((r, c, float(v)))
    return out


class COOMatrix:
    def __init__(self, nrows: int, ncols: int, triplets: Sequence[tuple[int, int, float]]):
        _validate_dims(nrows, ncols)
        clean = _validate_triplets(nrows, ncols, triplets)
        self.nrows = nrows
        self.ncols = ncols
        self.rows = [r for r, _, _ in clean]
        self.cols = [c for _, c, _ in clean]
        self.vals = [v for _, _, v in clean]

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
        _validate_dims(nrows, ncols)
        clean = _validate_triplets(nrows, ncols, triplets)
        self.nrows = nrows
        self.ncols = ncols
        buckets: list[dict[int, float]] = [{} for _ in range(nrows)]
        for r, c, v in clean:
            buckets[r][c] = buckets[r].get(c, 0.0) + v
        indptr = [0]
        indices = []
        data = []
        for b in buckets:
            for c in sorted(b.keys()):
                indices.append(c)
                data.append(b[c])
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
        _validate_dims(nrows, ncols)
        clean = _validate_triplets(nrows, ncols, triplets)
        self.nrows = nrows
        self.ncols = ncols
        buckets: list[dict[int, float]] = [{} for _ in range(ncols)]
        for r, c, v in clean:
            buckets[c][r] = buckets[c].get(r, 0.0) + v
        indptr = [0]
        indices = []
        data = []
        for b in buckets:
            for r in sorted(b.keys()):
                indices.append(r)
                data.append(b[r])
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
            for k in range(indptr[c], indptr[c + 1]):
                y[indices[k]] += data[k] * xc
        return y

    def mem_entries(self) -> int:
        return len(self.indptr) + len(self.indices) + len(self.data)


class ELLPACKMatrix:
    def __init__(self, nrows: int, ncols: int, triplets: Sequence[tuple[int, int, float]]):
        _validate_dims(nrows, ncols)
        clean = _validate_triplets(nrows, ncols, triplets)
        self.nrows = nrows
        self.ncols = ncols
        buckets: list[dict[int, float]] = [{} for _ in range(nrows)]
        for r, c, v in clean:
            buckets[r][c] = buckets[r].get(c, 0.0) + v
        k_max = max((len(b) for b in buckets), default=0)
        self.k_max = k_max
        col_idx = [-1] * (nrows * k_max)
        vals = [0.0] * (nrows * k_max)
        for r, b in enumerate(buckets):
            base = r * k_max
            for j, c in enumerate(sorted(b.keys())):
                col_idx[base + j] = c
                vals[base + j] = b[c]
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
                ci = col_idx[j]
                if ci >= 0:
                    acc += vals[j] * x[ci]
            y[r] = acc
        return y

    def mem_entries(self) -> int:
        return 2 * self.nrows * self.k_max
