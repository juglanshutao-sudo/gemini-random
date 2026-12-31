import unittest
import tempfile
from pathlib import Path
from src.auditor import audit_target
from src.engine import exit_code_for

ROOT = Path(__file__).resolve().parents[1]


class TestAppriseAuditorV2(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        v = audit_target(str(ROOT / "fixtures/vulnerable"))
        ids = {f.rule_id for f in v}
        self.assertTrue({"APPR-001", "APPR-002", "APPR-003", "APPR-004", "APPR-005", "APPR-006"}.issubset(ids))
        self.assertEqual(exit_code_for(v, "high"), 1)
        h = audit_target(str(ROOT / "fixtures/hardened"))
        self.assertEqual(h, [])

    def test_r4_custom_schemes_and_recursion_threshold(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n"
                "  apprise:\n"
                "    image: caronc/apprise:v1.11.0-rc1\n"
                "    environment:\n"
                "      APPRISE_STATELESS_URLS: 'json://user:pass@169.254.169.254/hook'\n"
                "      APPRISE_RECURSION_MAX: ' 2 '\n",
                encoding="utf-8",
            )
            fs = audit_target(td)
            ids = {f.rule_id for f in fs}
            self.assertTrue({"APPR-001", "APPR-002", "APPR-004"}.issubset(ids))


if __name__ == "__main__":
    unittest.main()
