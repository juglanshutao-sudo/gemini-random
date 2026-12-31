import unittest
from pathlib import Path
from src.rules import audit_directory


class TestAuditor(unittest.TestCase):
    def test_samples(self):
        root = Path(__file__).resolve().parents[1]
        self.assertGreaterEqual(len(audit_directory(root / "samples/vulnerable")), 4)
        self.assertEqual(len(audit_directory(root / "samples/hardened")), 0)


if __name__ == "__main__":
    unittest.main()
