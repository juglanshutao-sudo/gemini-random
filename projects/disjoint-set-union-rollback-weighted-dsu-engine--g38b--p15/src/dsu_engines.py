import math


class RollbackDSU:
    def __init__(self, n: int):
        if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
            raise ValueError("n must be positive int")
        self.n = n
        self.parent = list(range(n))
        self.size = [1] * n
        self.components = n
        self._history: list[tuple[int, int]] = []

    def _check(self, x: int) -> None:
        if not isinstance(x, int) or isinstance(x, bool) or not (0 <= x < self.n):
            raise IndexError(f"Element {x} out of bounds [0, {self.n})")

    def find(self, x: int) -> int:
        self._check(x)
        while self.parent[x] != x:
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            self._history.append((-1, -1))
            return False
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        self.components -= 1
        self._history.append((ra, rb))
        return True

    def snapshot(self) -> int:
        return len(self._history)

    def rollback(self, snap: int) -> None:
        if isinstance(snap, bool) or not isinstance(snap, int) or snap < 0 or snap > len(self._history):
            raise ValueError("Invalid snapshot")
        while len(self._history) > snap:
            ra, rb = self._history.pop()
            if ra != -1:
                self.parent[rb] = rb
                self.size[ra] -= self.size[rb]
                self.components += 1


class WeightedDSU:
    '''Iterative Potential DSU maintaining pot[b] - pot[a] = weight.'''
    def __init__(self, n: int):
        if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
            raise ValueError("n must be positive int")
        self.n = n
        self.parent = list(range(n))
        self.rank = [0] * n
        self.diff = [0.0] * n

    def _check(self, x: int) -> None:
        if isinstance(x, bool) or not isinstance(x, int) or not (0 <= x < self.n):
            raise IndexError("Out of bounds or invalid index type")

    def find(self, x: int) -> tuple[int, float]:
        self._check(x)
        path = []
        cur = x
        while self.parent[cur] != cur:
            path.append(cur)
            cur = self.parent[cur]
        root = cur
        acc = 0.0
        for node in reversed(path):
            acc += self.diff[node]
            self.diff[node] = acc
            self.parent[node] = root
        return root, self.diff[x]

    def relate(self, a: int, b: int, weight: float) -> bool:
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(float(weight)):
            raise ValueError("weight must be a finite number")
        w = float(weight)
        ra, da = self.find(a)
        rb, db = self.find(b)
        if ra == rb:
            return abs((db - da) - w) < 1e-9
        if self.rank[ra] < self.rank[rb]:
            self.parent[ra] = rb
            self.diff[ra] = db - da - w
        else:
            self.parent[rb] = ra
            self.diff[rb] = da - db + w
            if self.rank[ra] == self.rank[rb]:
                self.rank[ra] += 1
        return True

    def difference(self, a: int, b: int) -> float | None:
        ra, da = self.find(a)
        rb, db = self.find(b)
        if ra != rb:
            return None
        return db - da
