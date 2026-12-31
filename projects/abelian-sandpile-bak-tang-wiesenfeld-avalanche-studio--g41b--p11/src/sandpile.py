import numpy as np


class AbelianSandpile:
    def __init__(self, size: int = 31):
        if isinstance(size, bool) or not isinstance(size, int) or size < 1:
            raise ValueError("size must be an integer >= 1")
        self.size = size
        self.grid = np.zeros((size, size), dtype=np.int64)
        self.total_topples = 0
        self.avalanche_history: list[tuple[int, int]] = []  # (topples, waves)

    def drop(self, r: int, c: int, grains: int = 1) -> tuple[int, int]:
        if isinstance(r, bool) or isinstance(c, bool) or not isinstance(r, int) or not isinstance(c, int):
            raise TypeError("r and c must be integers")
        if isinstance(grains, bool) or not isinstance(grains, int) or grains < 0:
            raise ValueError("grains must be a non-negative integer")
        if not (0 <= r < self.size and 0 <= c < self.size):
            raise IndexError("Coordinate out of bounds")
        self.grid[r, c] += grains
        return self.relax()

    def relax(self) -> tuple[int, int]:
        topples = 0
        waves = 0
        g = self.grid
        while True:
            mask = g >= 4
            if not np.any(mask):
                break
            waves += 1
            transfers = g // 4
            topples += int(np.sum(transfers))
            g -= 4 * transfers
            if self.size > 1:
                g[1:, :] += transfers[:-1, :]
                g[:-1, :] += transfers[1:, :]
                g[:, 1:] += transfers[:, :-1]
                g[:, :-1] += transfers[:, 1:]
        self.total_topples += topples
        if topples > 0:
            self.avalanche_history.append((topples, waves))
        return topples, waves
