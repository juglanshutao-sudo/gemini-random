import unittest
import random
from src.algorithms import MATCHERS


def naive_find_all(text: str, pattern: str):
    if not pattern:
        return list(range(len(text) + 1))
    out = []
    start = 0
    while True:
        idx = text.find(pattern, start)
        if idx == -1:
            break
        out.append(idx)
        start = idx + 1
    return out


class TestStringSearch(unittest.TestCase):
    def test_overlapping_and_edges(self):
        cases = [
            ("aaaaa", "aa"),
            ("ababababa", "aba"),
            ("hello world", "xyz"),
            ("abc", ""),
            ("ab", "abcd"),
            ("mississippi", "issi"),
        ]
        for text, pat in cases:
            expected = naive_find_all(text, pat)
            for name, fn in MATCHERS.items():
                got, _ = fn(text, pat)
                self.assertEqual(got, expected, f"{name} mismatch on {text!r}, {pat!r}")

    def test_random_corpus(self):
        rng = random.Random(4302)
        for sigma in (2, 4, 26):
            alpha = [chr(97 + i) for i in range(sigma)]
            text = "".join(rng.choice(alpha) for _ in range(400))
            for m in (1, 3, 7, 15, 32):
                pat = "".join(rng.choice(alpha) for _ in range(m))
                expected = naive_find_all(text, pat)
                for name, fn in MATCHERS.items():
                    got, _ = fn(text, pat)
                    self.assertEqual(got, expected, f"{name} failed sigma={sigma} m={m}")


if __name__ == "__main__":
    unittest.main()
