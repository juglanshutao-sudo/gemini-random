import json, unittest
from io import StringIO
from contextlib import redirect_stdout
from pathlib import Path
from src.cli import main

class TestAuditor(unittest.TestCase):
    def setUp(self):
        self.base = Path(__file__).resolve().parent.parent / "samples"

    def test_vulnerable_fails_ci_and_valid_sarif(self):
        buf = StringIO()
        with redirect_stdout(buf):
            rc = main([str(self.base / "vulnerable"), "--format", "sarif", "--fail-on", "high"])
        self.assertEqual(rc, 2)
        sarif = json.loads(buf.getvalue())
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertGreaterEqual(len(sarif["runs"][0]["results"]), 3)

    def test_hardened_clean(self):
        buf = StringIO()
        with redirect_stdout(buf):
            rc = main([str(self.base / "hardened"), "--fail-on", "low"])
        self.assertEqual(rc, 0)

if __name__ == "__main__":
    unittest.main()
