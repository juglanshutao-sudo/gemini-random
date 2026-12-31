"""Kohonen Self-Organizing Map (SOM) with U-Matrix, quantization & topographic error."""
from __future__ import annotations
import numpy as np
from typing import Tuple


class KohonenSOM:
    def __init__(self, rows: int, cols: int, input_dim: int, lr0: float = 0.5, sigma0: float = None, seed: int = 42):
        self.rows = rows
        self.cols = cols
        self.input_dim = input_dim
        self.lr0 = lr0
        self.sigma0 = sigma0 if sigma0 is not None else max(rows, cols) / 2.0
        rng = np.random.default_rng(seed)
        self.weights = rng.uniform(0.0, 1.0, size=(rows, cols, input_dim))
        yy, xx = np.meshgrid(np.arange(rows), np.arange(cols), indexing="ij")
        self._grid_y = yy
        self._grid_x = xx

    def bmu(self, x: np.ndarray) -> Tuple[int, int]:
        diff = self.weights - x
        dist2 = np.sum(diff * diff, axis=2)
        idx = int(np.argmin(dist2))
        return divmod(idx, self.cols)

    def fit(self, data: np.ndarray, epochs: int = 200, seed: int = 42) -> None:
        rng = np.random.default_rng(seed)
        n = len(data)
        total_steps = max(1, epochs * n)
        step = 0
        for _ in range(epochs):
            order = rng.permutation(n)
            for idx in order:
                x = data[idx]
                t = step / total_steps
                lr = self.lr0 * np.exp(-2.5 * t)
                sigma = max(0.5, self.sigma0 * np.exp(-2.5 * t))
                br, bc = self.bmu(x)
                d2 = (self._grid_y - br) ** 2 + (self._grid_x - bc) ** 2
                h = np.exp(-d2 / (2.0 * sigma * sigma))[:, :, None]
                self.weights += lr * h * (x - self.weights)
                step += 1

    def u_matrix(self) -> np.ndarray:
        """Compute Unified Distance Matrix (mean Euclidean distance to 4-connected neighbors)."""
        u = np.zeros((self.rows, self.cols), dtype=np.float64)
        for r in range(self.rows):
            for c in range(self.cols):
                dists = []
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < self.rows and 0 <= nc < self.cols:
                        dists.append(float(np.linalg.norm(self.weights[r, c] - self.weights[nr, nc])))
                u[r, c] = sum(dists) / max(1, len(dists))
        return u

    def quantization_error(self, data: np.ndarray) -> float:
        errs = [float(np.linalg.norm(x - self.weights[self.bmu(x)])) for x in data]
        return float(np.mean(errs))

    def topographic_error(self, data: np.ndarray) -> float:
        """Fraction of samples whose 1st and 2nd BMUs are NOT adjacent on the 2D lattice."""
        non_adj = 0
        for x in data:
            dist2 = np.sum((self.weights - x) ** 2, axis=2).ravel()
            top2 = np.argpartition(dist2, 2)[:2]
            r1, c1 = divmod(int(top2[0]), self.cols)
            r2, c2 = divmod(int(top2[1]), self.cols)
            if abs(r1 - r2) + abs(c1 - c2) > 1:
                non_adj += 1
        return non_adj / max(1, len(data))
