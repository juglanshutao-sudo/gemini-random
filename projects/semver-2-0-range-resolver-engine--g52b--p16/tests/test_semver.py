import unittest
from src.semver_engine import parse_semver, satisfies, max_satisfying


class TestSemVer(unittest.TestCase):
    def test_precedence_and_build_ignored(self):
        self.assertLess(parse_semver("1.0.0-alpha"), parse_semver("1.0.0-alpha.1"))
        self.assertLess(parse_semver("1.0.0-alpha.1"), parse_semver("1.0.0-beta"))
        self.assertLess(parse_semver("1.0.0-rc.1"), parse_semver("1.0.0"))
        self.assertEqual(parse_semver("1.0.0+build.1"), parse_semver("1.0.0+build.2"))

    def test_caret_tilde_and_or_ranges(self):
        vers = ["0.2.3", "0.2.9", "0.3.0", "1.2.3", "1.9.0", "2.0.0-alpha.1", "2.0.0"]
        self.assertEqual(max_satisfying(vers, "^1.2.3"), "1.9.0")
        self.assertEqual(max_satisfying(vers, "~0.2.3"), "0.2.9")
        self.assertEqual(max_satisfying(vers, "^0.2.3 || >=2.0.0"), "2.0.0")
        self.assertFalse(satisfies("2.0.0-alpha.1", "^1.2.3"))

    def test_leading_zero_rejected(self):
        with self.assertRaises(ValueError):
            parse_semver("01.2.3")


if __name__ == "__main__":
    unittest.main()
