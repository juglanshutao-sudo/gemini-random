import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rules import _is_vuln_humhub, audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestHumHubAuditor(unittest.TestCase):
    def test_samples_and_branches(self):
        self.assertGreaterEqual(len(audit_directory(ROOT / "samples" / "vulnerable")), 4)
        self.assertEqual(len(audit_directory(ROOT / "samples" / "hardened")), 0)
        self.assertTrue(_is_vuln_humhub((1, 18, 6), False))
        self.assertFalse(_is_vuln_humhub((1, 18, 7), False))
        self.assertTrue(_is_vuln_humhub((1, 19, 0), False))
        self.assertFalse(_is_vuln_humhub((1, 19, 1), False))


if __name__ == "__main__":
    unittest.main()
