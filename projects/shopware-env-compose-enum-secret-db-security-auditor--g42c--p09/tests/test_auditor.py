import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rules import _is_vuln_shopware, audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestShopwareAuditor(unittest.TestCase):
    def test_samples_and_4part_branches(self):
        self.assertGreaterEqual(len(audit_directory(ROOT / "samples" / "vulnerable")), 4)
        self.assertEqual(len(audit_directory(ROOT / "samples" / "hardened")), 0)
        self.assertTrue(_is_vuln_shopware((6, 6, 10, 14), False))
        self.assertFalse(_is_vuln_shopware((6, 6, 10, 15), False))
        self.assertTrue(_is_vuln_shopware((6, 7, 8, 0), False))
        self.assertFalse(_is_vuln_shopware((6, 7, 8, 1), False))


if __name__ == "__main__":
    unittest.main()
