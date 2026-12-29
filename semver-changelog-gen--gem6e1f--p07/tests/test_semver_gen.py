import unittest
from semver_gen import release_plan


class TestSemverGen(unittest.TestCase):
    def test_major_minor_patch_and_pre1_bumps(self):
        r_maj = release_plan("1.4.2", ["feat(api)!: drop v1 endpoints", "fix(auth): refresh token race"])
        self.assertEqual(r_maj["next"], "2.0.0")
        self.assertIn("### Breaking Changes", r_maj["changelog"])

        r_pre = release_plan("0.4.2", ["feat!: break pre-1.0 schema"])
        self.assertEqual(r_pre["next"], "0.5.0")

        r_min = release_plan("1.4.2", ["feat(ui): dark mode", "fix: typo"])
        self.assertEqual(r_min["next"], "1.5.0")

        r_pat = release_plan("1.4.2", ["fix(sql): escape quotes"])
        self.assertEqual(r_pat["next"], "1.4.3")


if __name__ == "__main__":
    unittest.main()
