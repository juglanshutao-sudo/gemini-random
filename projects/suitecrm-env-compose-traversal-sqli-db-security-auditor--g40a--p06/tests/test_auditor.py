import tempfile
import unittest
from pathlib import Path
from src.rules import audit_directory


class TestSuiteCRMAuditor(unittest.TestCase):
    def test_samples(self):
        root = Path(__file__).resolve().parents[1]
        self.assertGreaterEqual(len(audit_directory(root / "samples/vulnerable")), 4)
        self.assertEqual(len(audit_directory(root / "samples/hardened")), 0)

    def test_multi_branch_versions_and_regressions(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            for tag, expect_vuln in [("6.5.29", True), ("7.15.1", True), ("7.15.2", False), ("7.15.2-rc1", True),
                                     ("8.10.1", True), ("8.10.2", False), ("8.10.2-rc1", True)]:
                (p / "docker-compose.yml").write_text(
                    f"services:\n  suitecrm:\n    image: bitnami/suitecrm:{tag}\n"
                    "    environment:\n      APP_SECRET: S9xK#2pQ8vL1mN4zR7wT\n      DB_PASSWORD_FILE: /run/secrets/db_pw\n",
                    encoding="utf-8",
                )
                ids = {x["rule_id"] for x in audit_directory(p)}
                self.assertEqual("SCRM-002" in ids, expect_vuln, msg=f"tag={tag}")
                self.assertNotIn("SCRM-004", ids)


if __name__ == "__main__":
    unittest.main()
