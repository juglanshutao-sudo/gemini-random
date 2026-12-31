import unittest
import tempfile
from pathlib import Path
from src.auditor import audit_target
from src.engine import exit_code_for

ROOT = Path(__file__).resolve().parents[1]


class TestCalibreWebAuditorV2(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        v = audit_target(str(ROOT / "fixtures/vulnerable"))
        ids = {f.rule_id for f in v}
        self.assertTrue({"CW-001", "CW-002", "CW-003", "CW-004", "CW-005", "CW-006"}.issubset(ids))
        self.assertEqual(exit_code_for(v, "high"), 1)
        h = audit_target(str(ROOT / "fixtures/hardened"))
        self.assertEqual(h, [])

    def test_r4_fail_closed_secret_and_cwa_fork(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n"
                "  cwa:\n"
                "    image: ghcr.io/myorg/custom-cwa:4.0.6\n"
                "    ports:\n"
                "      - '8083:8083'\n",
                encoding="utf-8",
            )
            fs = audit_target(td)
            ids = {f.rule_id for f in fs}
            self.assertIn("CW-001", ids)  # detected as CWA <= 4.0.6 via sname/image
            self.assertIn("CW-004", ids)  # fail-closed when FLASK_SECRET_KEY omitted
            self.assertIn("CW-006", ids)


if __name__ == "__main__":
    unittest.main()
