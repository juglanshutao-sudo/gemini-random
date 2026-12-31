import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from engine import is_public_port_binding, is_weak_secret, parse_semver_tuple, should_fail, to_sarif
from rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestPiwigoAuditor(unittest.TestCase):
    def test_samples(self):
        self.assertGreaterEqual(len(audit_directory(ROOT / "samples" / "vulnerable")), 4)
        self.assertEqual(len(audit_directory(ROOT / "samples" / "hardened")), 0)

    def test_version_boundaries_and_engine_hardening(self):
        self.assertEqual(parse_semver_tuple("16.4.0-source"), ((16, 4, 0), False))
        self.assertEqual(parse_semver_tuple("16.4.0-rc1"), ((16, 4, 0), True))
        self.assertTrue(is_public_port_binding("8080"))
        self.assertFalse(is_public_port_binding("127.0.0.1:8080:80"))
        self.assertTrue(should_fail([{"severity": "LOW"}], "INFO"))
        self.assertFalse(is_weak_secret("X9#kL2$mN4!pQ7@test_9z8y7x6w"))
        self.assertTrue(is_weak_secret("placeholder12345"))
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "compose.yaml").write_text(
                "services:\n  piwigo:\n    image: lscr.io/linuxserver/piwigo:16.4.0-rc1\n    ports:\n      - '127.0.0.1:8080:80' # local only\n    environment:\n      - MYSQL_PASSWORD=X9#kL2$mN4!pQ7@vB3z\n  mariadb:\n    image: mariadb:11.4\n    ports:\n      - '3306:3306'\n",
                encoding="utf-8",
            )
            fs = audit_directory(p)
            rids = {f["rule_id"] for f in fs}
            self.assertIn("PIWIGO-002", rids)
            self.assertIn("PIWIGO-DB-001", rids)
            self.assertNotIn("PIWIGO-005", rids)
            sarif = to_sarif("piwigo-auditor", fs)
            self.assertGreaterEqual(len(sarif["runs"][0]["tool"]["driver"]["rules"]), 2)


if __name__ == "__main__":
    unittest.main()
