"""Kohonen Self-Organizing Map (SOM) with U-Matrix, quantization & topographic error (V2 hardened)."""
from __future__ import annotations
import argparse
import json
import numpy as np
from typing import Tuple


class KohonenSOM:
    def __init__(self, rows: int, cols: int, input_dim: int, lr0: float = 0.5, sigma0: float = None, seed: int = 42):
        if rows < 1 or cols < 1 or input_dim < 1:
            raise ValueError("rows, cols, and input_dim must be >= 1")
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
        return divmod(int(np.argmin(dist2)), self.cols)

    def fit(self, data: np.ndarray, epochs: int = 200, seed: int = 42) -> None:
        if len(data) == 0:
            return
        rng = np.random.default_rng(seed)
        n = len(data)
        total_steps = max(1, epochs * n)
        step = 0
        for _ in range(epochs):
            for idx in rng.permutation(n):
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
        u = np.zeros((self.rows, self.cols), dtype=np.float64)
        for r in range(self.rows):
            for c in range(self.cols):
                dists = []
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < self.rows and 0 <= nc < self.cols:
                        dists.append(float(np.linalg.norm(self.weights[r, c] - self.weights[nr, nc])))
                u[r, c] = sum(dists) / len(dists) if dists else 0.0
        return u

    def quantization_error(self, data: np.ndarray) -> float:
        if len(data) == 0:
            return 0.0
        return float(np.mean([float(np.linalg.norm(x - self.weights[self.bmu(x)])) for x in data]))

    def topographic_error(self, data: np.ndarray) -> float:
        if len(data) == 0 or self.rows * self.cols < 2:
            return 0.0
        non_adj = 0
        for x in data:
            dist2 = np.sum((self.weights - x) ** 2, axis=2).ravel()
            top2 = np.argpartition(dist2, 1)[:2]
            r1, c1 = divmod(int(top2[0]), self.cols)
            r2, c2 = divmod(int(top2[1]), self.cols)
            if abs(r1 - r2) + abs(c1 - c2) > 1:
                non_adj += 1
        return non_adj / len(data)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Kohonen SOM Trainer")
    ap.add_argument("--size", type=int, default=8)
    ap.add_argument("--epochs", type=int, default=50)
    args = ap.parse_args()
    rng = np.random.default_rng(7)
    data = rng.uniform(0, 1, size=(40, 3))
    som = KohonenSOM(args.size, args.size, 3)
    som.fit(data, epochs=args.epochs)
    print(json.dumps({"qe": round(som.quantization_error(data), 4), "te": round(som.topographic_error(data), 4)}))
