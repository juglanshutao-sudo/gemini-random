import tempfile
import unittest
from pathlib import Path
from src.rules import audit_directory


class TestMantisBTAuditor(unittest.TestCase):
    def test_samples(self):
        root = Path(__file__).resolve().parents[1]
        v = audit_directory(root / "samples/vulnerable")
        h = audit_directory(root / "samples/hardened")
        self.assertGreaterEqual(len(v), 4)
        self.assertEqual(len(h), 0)

    def test_v2_regressions(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            # Build-only service + bare $VAR + bogus *_FILE + inline comment
            (p / "docker-compose.yml").write_text(
                "services:\n"
                "  mantisbt: # main app\n"
                "    build: .\n"
                "    environment:\n"
                "      MANTIS_CRYPTO_MASTER_SALT_FILE: $MISSING_FILE\n"
                "      MANTIS_DB_PASSWORD: $UNSET_BARE_VAR_12345\n",
                encoding="utf-8",
            )
            f = audit_directory(p)
            ids = {x["rule_id"] for x in f}
            self.assertIn("MANTIS-003", ids)
            self.assertIn("MANTIS-004", ids)
            self.assertTrue(all("'mantisbt'" in x["message"] for x in f))

            # Custom private registry image must still be audited
            (p / "docker-compose.yml").write_text(
                "services:\n"
                "  mantisbt:\n"
                "    image: registry.corp.local/internal/bugtracker:2.28.2\n"
                "    ports:\n"
                "      - '8989:80'\n",
                encoding="utf-8",
            )
            ids2 = {x["rule_id"] for x in audit_directory(p)}
            self.assertIn("MANTIS-002", ids2)
            self.assertIn("MANTIS-005", ids2)


if __name__ == "__main__":
    unittest.main()
