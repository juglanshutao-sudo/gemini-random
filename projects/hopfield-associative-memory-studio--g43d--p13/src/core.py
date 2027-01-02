"""Hopfield Associative Memory Network with Hebbian and Storkey learning rules."""
from __future__ import annotations

import random
from typing import List, Tuple


def _validate_pattern(p: List[int]) -> None:
    if not p or any(isinstance(v, bool) or v not in (-1, 1) for v in p):
        raise ValueError("Patterns must be non-empty lists of -1 and +1")


class HopfieldNetwork:
    def __init__(self, n_neurons: int, rule: str = "hebbian") -> None:
        if isinstance(n_neurons, bool) or not isinstance(n_neurons, int) or n_neurons < 2:
            raise ValueError("n_neurons must be an integer >= 2")
        if rule not in ("hebbian", "storkey"):
            raise ValueError("rule must be 'hebbian' or 'storkey'")
        self.n = n_neurons
        self.rule = rule
        self.weights: List[List[float]] = [[0.0] * n_neurons for _ in range(n_neurons)]

    def train(self, patterns: List[List[int]]) -> None:
        if not patterns:
            raise ValueError("patterns must be non-empty")
        for p in patterns:
            _validate_pattern(p)
            if len(p) != self.n:
                raise ValueError("all patterns must match n_neurons")
        self.weights = [[0.0] * self.n for _ in range(self.n)]
        if self.rule == "hebbian":
            inv_n = 1.0 / self.n
            for p in patterns:
                for i in range(self.n):
                    pi = p[i]
                    row = self.weights[i]
                    for j in range(self.n):
                        if i != j:
                            row[j] += pi * p[j] * inv_n
        else:
            # Storkey incremental local-field rule: higher storage capacity (~0.38N vs ~0.138N)
            inv_n = 1.0 / self.n
            for p in patterns:
                h = [0.0] * self.n
                for i in range(self.n):
                    s = 0.0
                    row = self.weights[i]
                    for k in range(self.n):
                        if k != i:
                            s += row[k] * p[k]
                    h[i] = s
                new_w = [row[:] for row in self.weights]
                for i in range(self.n):
                    for j in range(self.n):
                        if i != j:
                            hij = h[i] - self.weights[i][j] * p[j]
                            hji = h[j] - self.weights[j][i] * p[i]
                            new_w[i][j] += (p[i] * p[j] - p[i] * hji - hij * p[j]) * inv_n
                self.weights = new_w

    def energy(self, state: List[int]) -> float:
        _validate_pattern(state)
        if len(state) != self.n:
            raise ValueError(f"state length {len(state)} != n_neurons {self.n}")
        e = 0.0
        for i in range(self.n):
            si = state[i]
            row = self.weights[i]
            for j in range(self.n):
                e += row[j] * si * state[j]
        return -0.5 * e

    def recall(self, state: List[int], max_sweeps: int = 20, seed: int = 42) -> Tuple[List[int], List[float]]:
        """Asynchronous Glauber/sign updates; guarantees monotonic Lyapunov energy descent."""
        _validate_pattern(state)
        if len(state) != self.n:
            raise ValueError(f"state length {len(state)} != n_neurons {self.n}")
        if isinstance(max_sweeps, bool) or not isinstance(max_sweeps, int) or max_sweeps < 0:
            raise ValueError("max_sweeps must be a non-negative integer")
        cur = list(state)
        energies = [self.energy(cur)]
        rng = random.Random(seed)
        indices = list(range(self.n))
        for _ in range(max_sweeps):
            changed = False
            rng.shuffle(indices)
            for i in indices:
                field = sum(self.weights[i][j] * cur[j] for j in range(self.n))
                nxt = 1 if field >= 0.0 else -1
                if nxt != cur[i]:
                    cur[i] = nxt
                    changed = True
            energies.append(self.energy(cur))
            if not changed:
                break
        return cur, energies
