import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rules import _is_vuln_contao, audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestContaoAuditor(unittest.TestCase):
    def test_samples_and_branches(self):
        self.assertGreaterEqual(len(audit_directory(ROOT / "samples" / "vulnerable")), 4)
        self.assertEqual(len(audit_directory(ROOT / "samples" / "hardened")), 0)
        self.assertTrue(_is_vuln_contao((5, 3, 49), False))
        self.assertFalse(_is_vuln_contao((5, 3, 50), False))
        self.assertTrue(_is_vuln_contao((5, 7, 11), False))
        self.assertFalse(_is_vuln_contao((5, 7, 12), False))


if __name__ == "__main__":
    unittest.main()
