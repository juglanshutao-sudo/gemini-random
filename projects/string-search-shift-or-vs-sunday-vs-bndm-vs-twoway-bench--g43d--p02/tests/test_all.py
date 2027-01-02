import unittest
import random
from src.algorithms import MATCHERS, search_shift_or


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
    def test_overlapping_edges_unicode_and_long_patterns(self):
        cases = [
            ("", ""),
            ("", "a"),
            ("aaaaa", "aa"),
            ("ababababa", "aba"),
            ("exactmatch", "exactmatch"),
            ("hello world", "xyz"),
            ("abc", ""),
            ("ab", "abcd"),
            ("東京タワー東京", "東京"),
            ("ab" * 80, "ab" * 35),  # m=70 > 64 bits
            ("a" * 150, "a" * 65),
        ]
        for text, pat in cases:
            expected = naive_find_all(text, pat)
            for name, fn in MATCHERS.items():
                got, reads = fn(text, pat)
                self.assertEqual(got, expected, f"{name} mismatch on {pat[:12]!r}")
                self.assertGreaterEqual(reads, 0)
        _, sr = search_shift_or("abcdef", "cd")
        self.assertEqual(sr, 6)

    def test_random_corpus_including_gt64(self):
        rng = random.Random(4302)
        for sigma in (2, 4, 26):
            alpha = [chr(97 + i) for i in range(sigma)]
            text = "".join(rng.choice(alpha) for _ in range(450))
            for m in (1, 3, 7, 15, 32, 64, 65, 97):
                pat = "".join(rng.choice(alpha) for _ in range(m))
                expected = naive_find_all(text, pat)
                for name, fn in MATCHERS.items():
                    got, _ = fn(text, pat)
                    self.assertEqual(got, expected, f"{name} failed sigma={sigma} m={m}")

    def test_validation(self):
        for fn in MATCHERS.values():
            with self.assertRaises(TypeError):
                fn(b"abc", "a")


if __name__ == "__main__":
    unittest.main()
