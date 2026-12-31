import random, unittest
from src.z_engine import z_array, find_all_occurrences, minimal_period, borders


class TestZEngine(unittest.TestCase):
    def test_random_occurrences_vs_naive(self):
        rng = random.Random(42)
        for _ in range(40):
            text = "".join(rng.choices("abc", k=60))
            pat = "".join(rng.choices("abc", k=rng.randint(1, 5)))
            expected = [i for i in range(len(text) - len(pat) + 1) if text[i:i + len(pat)] == pat]
            self.assertEqual(find_all_occurrences(text, pat), expected)

    def test_period_borders_and_type_checks(self):
        self.assertEqual(minimal_period("ababab"), 2)
        self.assertEqual(borders("ababa"), [1, 3])
        with self.assertRaises(TypeError):
            z_array(b"abc")
        with self.assertRaises(TypeError):
            find_all_occurrences("abc", None)
