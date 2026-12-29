import unittest
from semver_gen import split_commit_blocks, release_plan, parse_commit

class TestSemVerV3(unittest.TestCase):
    def test_multiline_breaking_footer_and_prerelease(self):
        raw = """feat(api): add v2 endpoint

BREAKING CHANGE: removed v1 auth token

fix: minor bug
"""
        blocks = split_commit_blocks(raw)
        self.assertEqual(len(blocks), 2)
        rep = release_plan("1.2.3-rc.1+build.4", blocks)
        self.assertEqual(rep["next"], "2.0.0")
        self.assertEqual(rep["bump"], "MAJOR")

    def test_non_cc_breaking_hyphen_footer(self):
        c = parse_commit("Legacy refactor\n\nBREAKING-CHANGE: dropped old flag")
        self.assertTrue(c["breaking"])

if __name__ == "__main__":
    unittest.main()
