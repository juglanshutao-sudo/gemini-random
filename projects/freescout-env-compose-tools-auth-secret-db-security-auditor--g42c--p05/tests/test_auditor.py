import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestFreeScoutAuditor(unittest.TestCase):
    def test_samples(self):
        self.assertGreaterEqual(len(audit_directory(ROOT / "samples" / "vulnerable")), 4)
        self.assertEqual(len(audit_directory(ROOT / "samples" / "hardened")), 0)


if __name__ == "__main__":
    unittest.main()
