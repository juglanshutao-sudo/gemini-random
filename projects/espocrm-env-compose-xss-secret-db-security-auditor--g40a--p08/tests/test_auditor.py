import tempfile
import unittest
from pathlib import Path
from src.rules import audit_directory


class TestEspoCRMAuditor(unittest.TestCase):
    def test_samples(self):
        root = Path(__file__).resolve().parents[1]
        self.assertGreaterEqual(len(audit_directory(root / "samples/vulnerable")), 4)
        self.assertEqual(len(audit_directory(root / "samples/hardened")), 0)

    def test_salt_cannot_mask_weak_crypt_key(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n  espocrm:\n    image: espocrm/espocrm:9.3.9\n"
                "    environment:\n"
                "      ESPOCRM_CONFIG_PASSWORD_SALT: StrongSaltValue#987654\n"
                "      ESPOCRM_CRYPT_KEY: changeme\n"
                "      ESPOCRM_DATABASE_PASSWORD_FILE: /run/secrets/db_pw\n",
                encoding="utf-8",
            )
            self.assertIn("ESPO-003", {x["rule_id"] for x in audit_directory(p)})


if __name__ == "__main__":
    unittest.main()
