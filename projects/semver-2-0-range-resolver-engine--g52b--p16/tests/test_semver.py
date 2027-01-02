import unittest
from src.semver_engine import parse_semver, satisfies, max_satisfying


class TestSemVer(unittest.TestCase):
    def test_precedence_and_hash_contract(self):
        a = parse_semver("1.0.0+build.1")
        b = parse_semver("1.0.0+build.2")
        self.assertEqual(a, b)
        self.assertEqual(hash(a), hash(b))
        self.assertEqual(len({a, b}), 1)
        self.assertLess(parse_semver("1.0.0-alpha.1"), parse_semver("1.0.0-beta"))

    def test_v2_hyphen_wildcard_and_prerelease_isolation(self):
        self.assertTrue(satisfies("1.5.0", "1.0.0 - 2.0.0"))
        self.assertFalse(satisfies("2.0.0-alpha.1", ">=1.0.0"))
        self.assertTrue(satisfies("1.2.3", "*"))
        with self.assertRaises(ValueError):
            satisfies("1.0.0", "")
        with self.assertRaises(ValueError):
            parse_semver("1.0.0\n")


if __name__ == "__main__":
    unittest.main()
