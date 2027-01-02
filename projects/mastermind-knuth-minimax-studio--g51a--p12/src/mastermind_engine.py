"""Mastermind exact Knuth (1977) 5-guess worst-case minimax solver V2 with strict validation."""

from __future__ import annotations
from itertools import product


def score_guess(secret: tuple[int, ...], guess: tuple[int, ...]) -> tuple[int, int]:
    if len(secret) != len(guess):
        raise ValueError("Secret and guess must have equal length.")
    for x in (*secret, *guess):
        if isinstance(x, bool) or not isinstance(x, int) or x < 0:
            raise ValueError("Peg colors must be non-negative integers (not bool).")
    blacks = sum(1 for s, g in zip(secret, guess) if s == g)
    s_rem: dict[int, int] = {}
    g_rem: dict[int, int] = {}
    for s, g in zip(secret, guess):
        if s != g:
            s_rem[s] = s_rem.get(s, 0) + 1
            g_rem[g] = g_rem.get(g, 0) + 1
    whites = sum(min(cnt, g_rem.get(col, 0)) for col, cnt in s_rem.items())
    return (blacks, whites)


class KnuthMastermindSolver:
    def __init__(self, colors: int = 6, length: int = 4):
        if isinstance(colors, bool) or isinstance(length, bool) or colors < 2 or length < 1:
            raise ValueError("Invalid Mastermind parameters.")
        self.colors = colors
        self.length = length
        self.all_codes = list(product(range(colors), repeat=length))
        self.candidates = list(self.all_codes)
        self.turn = 0

    def _validate_code(self, code: tuple[int, ...]) -> None:
        if len(code) != self.length:
            raise ValueError(f"Code length must be {self.length}.")
        for c in code:
            if isinstance(c, bool) or not isinstance(c, int) or not (0 <= c < self.colors):
                raise ValueError(f"Color {c!r} out of range 0..{self.colors - 1}.")

    def filter_candidates(self, guess: tuple[int, ...], feedback: tuple[int, int]) -> int:
        self._validate_code(guess)
        b, w = feedback
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in (b, w)) or (b + w > self.length):
            raise ValueError(f"Invalid feedback {feedback}.")
        self.candidates = [c for c in self.candidates if score_guess(c, guess) == feedback]
        return len(self.candidates)

    def next_guess(self) -> tuple[int, ...]:
        self.turn += 1
        if self.turn == 1 and self.colors == 6 and self.length == 4:
            return (0, 0, 1, 1)
        if len(self.candidates) <= 1:
            if not self.candidates:
                raise ValueError("Inconsistent feedback: no valid candidates remain.")
            return self.candidates[0]
        cand_set = set(self.candidates)
        best_guess = self.candidates[0]
        best_key = (10**9, 1)
        for g in self.all_codes:
            buckets: dict[tuple[int, int], int] = {}
            for s in self.candidates:
                fb = score_guess(s, g)
                buckets[fb] = buckets.get(fb, 0) + 1
            worst = max(buckets.values())
            key = (worst, 0 if g in cand_set else 1)
            if key < best_key:
                best_key = key
                best_guess = g
        return best_guess

    def solve(self, secret: tuple[int, ...]) -> list[tuple[tuple[int, ...], tuple[int, int]]]:
        self._validate_code(secret)
        history = []
        while True:
            g = self.next_guess()
            fb = score_guess(secret, g)
            history.append((g, fb))
            if fb[0] == self.length:
                return history
            self.filter_candidates(g, fb)
