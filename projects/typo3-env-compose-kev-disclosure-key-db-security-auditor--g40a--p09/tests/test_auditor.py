import tempfile
import unittest
from pathlib import Path
from src.rules import audit_directory


class TestTYPO3Auditor(unittest.TestCase):
    def test_samples(self):
        root = Path(__file__).resolve().parents[1]
        self.assertGreaterEqual(len(audit_directory(root / "samples/vulnerable")), 4)
        self.assertEqual(len(audit_directory(root / "samples/hardened")), 0)

    def test_sqlite_exemption_nested_vars_and_branches(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            # Pure SQLite + nested TYPO3__SYS__encryptionKey
            (p / "docker-compose.yml").write_text(
                "services:\n  typo3:\n    image: martinhelmich/typo3:13.4.40\n"
                "    environment:\n"
                "      TYPO3__SYS__encryptionKey: X9kP#2mQ8vL1nR4zW7yT3cB6\n"
                "      TYPO3__DB__Connections__Default__driver: pdo_sqlite\n",
                encoding="utf-8",
            )
            self.assertEqual(len(audit_directory(p)), 0)

            for tag, expect_vuln in [("12.4.25", True), ("13.4.39", True), ("13.4.40", False), ("14.3.11", True), ("14.3.12", False)]:
                (p / "docker-compose.yml").write_text(
                    f"services:\n  typo3:\n    image: martinhelmich/typo3:{tag}\n"
                    "    environment:\n      TYPO3_ENCRYPTION_KEY: X9kP#2mQ8vL1nR4zW7yT3cB6\n      TYPO3_DB_DRIVER: pdo_sqlite\n",
                    encoding="utf-8",
                )
                ids = {x["rule_id"] for x in audit_directory(p)}
                self.assertEqual("TYPO3-002" in ids, expect_vuln, msg=f"tag={tag}")


if __name__ == "__main__":
    unittest.main()
