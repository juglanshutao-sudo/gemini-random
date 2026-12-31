import unittest
import tempfile
from pathlib import Path
from src.auditor import audit_target
from src.engine import exit_code_for

ROOT = Path(__file__).resolve().parents[1]


class TestBueAuditorV2(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        v = audit_target(str(ROOT / "fixtures/vulnerable"))
        ids = {f.rule_id for f in v}
        self.assertTrue({"BUE-001", "BUE-002", "BUE-003", "BUE-004", "BUE-005"}.issubset(ids))
        self.assertEqual(exit_code_for(v, "high"), 1)
        h = audit_target(str(ROOT / "fixtures/hardened"))
        self.assertEqual(h, [])

    def test_r4_bypasses_and_false_positives(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "secrets.env").write_text("MARIADB_ALLOW_EMPTY_ROOT_PASSWORD=yes\n", encoding="utf-8")
            (p / "docker-compose.yml").write_text(
                "services:\n"
                "  blueprintue:\n"
                "    image: blueprintue/blueprintue-self-hosted-edition:4.3.7-rc1\n"
                "  bue-db:\n"
                "    image: percona:8.0\n"
                "    env_file:\n"
                "      - ./secrets.env\n"
                "    environment:\n"
                "      MYSQL_ROOT_PASSWORD_FILE: ''\n"
                "    ports:\n"
                "      - '13306:8080'\n"
                "    network_mode: host\n",
                encoding="utf-8",
            )
            fs = audit_target(td)
            ids = {f.rule_id for f in fs}
            self.assertIn("BUE-001", ids)  # caught via env_file + MARIADB_ALLOW_EMPTY_ROOT_PASSWORD
            self.assertIn("BUE-002", ids)  # 4.3.7-rc1 < 4.3.7
            self.assertIn("BUE-003", ids)  # network_mode: host (not 13306:8080 FP)
            self.assertIn("BUE-004", ids)  # empty MYSQL_ROOT_PASSWORD_FILE rejected
            port_fs = [f for f in fs if f.rule_id == "BUE-003"]
            self.assertEqual(len(port_fs), 1)
            self.assertIn("network_mode", port_fs[0].evidence)


if __name__ == "__main__":
    unittest.main()
