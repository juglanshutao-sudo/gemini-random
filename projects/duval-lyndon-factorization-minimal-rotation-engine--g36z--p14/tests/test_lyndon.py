import random, unittest
from src.lyndon_engine import duval_lyndon_factorization, minimal_rotation, verify_lyndon_factors

class TestLyndonEngine(unittest.TestCase):
    def test_random_duval_and_booth(self):
        rng = random.Random(42)
        for _ in range(100):
            s = "".join(rng.choice("abc") for _ in range(rng.randint(0, 25)))
            factors = duval_lyndon_factorization(s)
            self.assertTrue(verify_lyndon_factors(s, factors))
            brute = min(s[i:] + s[:i] for i in range(len(s))) if s else ""
            self.assertEqual(minimal_rotation(s), brute)

    def test_type_guard(self):
        with self.assertRaises(TypeError):
            duval_lyndon_factorization(b"abc")

if __name__ == "__main__":
    unittest.main()
