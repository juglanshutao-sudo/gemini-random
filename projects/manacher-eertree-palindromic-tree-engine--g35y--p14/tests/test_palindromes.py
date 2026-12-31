import unittest
from src.palindromes import Eertree, manacher_longest


class TestPalindromes(unittest.TestCase):
    def test_bruteforce_parity_including_sentinels_and_unicode(self):
        for text in ("", "a", "^#$", "a^#b$a", "abacaba", "banana", "😀abacaba😀"):
            _, ln, sub = manacher_longest(text)
            self.assertEqual(sub, sub[::-1])
            et = Eertree(text)
            got = et.distinct_palindromes_with_counts()
            exp = {}
            for i in range(len(text)):
                for j in range(i + 1, len(text) + 1):
                    w = text[i:j]
                    if w == w[::-1]:
                        exp[w] = exp.get(w, 0) + 1
            self.assertEqual(got, exp)
            self.assertEqual(ln, max((len(k) for k in exp), default=0))
        with self.assertRaises(ValueError):
            Eertree().add_char("ab")


if __name__ == "__main__":
    unittest.main()
