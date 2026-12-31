import numpy as np


class AbelianSandpile:
    def __init__(self, size=21):
        if isinstance(size, bool) or not isinstance(size, int) or size < 1:
            raise ValueError("size must be integer >= 1")
        self.size = size
        self.grid = np.zeros((size, size), dtype=np.int64)

    def drop(self, r, c, grains=1):
        if isinstance(grains, bool) or not isinstance(grains, int) or grains < 0:
            raise ValueError("grains must be non-negative int")
        if not (0 <= r < self.size and 0 <= c < self.size):
            raise IndexError("cell out of bounds")
        self.grid[r, c] += grains
        return self.relax()

    def relax(self):
        topples = 0
        while True:
            unstable = self.grid >= 4
            if not np.any(unstable):
                break
            q = self.grid // 4
            topples += int(np.sum(q))
            self.grid %= 4
            if self.size > 1:
                self.grid[1:, :] += q[:-1, :]
                self.grid[:-1, :] += q[1:, :]
                self.grid[:, 1:] += q[:, :-1]
                self.grid[:, :-1] += q[:, 1:]
        return topples

    def is_stable(self):
        return bool(np.all(self.grid < 4))
