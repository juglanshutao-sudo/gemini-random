import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from engine import should_fail, to_sarif
from rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestLimeSurveyAuditor(unittest.TestCase):
    def test_samples(self):
        self.assertGreaterEqual(len(audit_directory(ROOT / "samples" / "vulnerable")), 4)
        self.assertEqual(len(audit_directory(ROOT / "samples" / "hardened")), 0)

    def test_boundaries_and_debug_http(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n  limesurvey:\n    image: martialblog/limesurvey:7.15.1-rc1\n    environment:\n      - ADMIN_PASSWORD=Z8$mK3!vP9@xQ2wL5n\n      - DB_PASSWORD=B7#nR4!qM8@wL2xP6v\n      - LIMESURVEY_DEBUG=true\n      - PUBLIC_URL=http://survey.example.org\n",
                encoding="utf-8",
            )
            fs = audit_directory(p)
            rids = {f["rule_id"] for f in fs}
            self.assertIn("LIME-002", rids)
            self.assertIn("LIME-006", rids)
            self.assertIn("LIME-007", rids)
            self.assertTrue(should_fail(fs, "INFO"))
            self.assertGreaterEqual(len(to_sarif("limesurvey-auditor", fs)["runs"][0]["tool"]["driver"]["rules"]), 3)


if __name__ == "__main__":
    unittest.main()
