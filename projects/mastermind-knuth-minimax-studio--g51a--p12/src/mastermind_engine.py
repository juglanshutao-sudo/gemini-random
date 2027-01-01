"""Mastermind exact Knuth (1977) 5-guess worst-case minimax solver (6 colors, 4 pegs -> 1296 codes)."""

from __future__ import annotations
from itertools import product


def score_guess(secret: tuple[int, ...], guess: tuple[int, ...]) -> tuple[int, int]:
    """Return (black_pegs, white_pegs) exact Mastermind feedback."""
    if len(secret) != len(guess):
        raise ValueError("Secret and guess must have equal length.")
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
        if colors < 2 or length < 1:
            raise ValueError("Invalid Mastermind parameters.")
        self.colors = colors
        self.length = length
        self.all_codes = list(product(range(colors), repeat=length))
        self.candidates = list(self.all_codes)
        self.turn = 0

    def filter_candidates(self, guess: tuple[int, ...], feedback: tuple[int, int]) -> int:
        self.candidates = [c for c in self.candidates if score_guess(c, guess) == feedback]
        return len(self.candidates)

    def next_guess(self) -> tuple[int, ...]:
        self.turn += 1
        if self.turn == 1 and self.colors == 6 and self.length == 4:
            return (0, 0, 1, 1)  # Knuth canonical opening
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
        history = []
        while True:
            g = self.next_guess()
            fb = score_guess(secret, g)
            history.append((g, fb))
            if fb[0] == self.length:
                return history
            self.filter_candidates(g, fb)
