import pathlib
import tempfile
import unittest
from src.auditor import audit_docuseal


class TestDocuSealAuditor(unittest.TestCase):
    def test_detects_docuseal_issues(self):
        with tempfile.TemporaryDirectory() as td:
            env = pathlib.Path(td) / ".env"
            cmp = pathlib.Path(td) / "docker-compose.yml"
            env.write_text("SECRET_KEY_BASE=changeme\nFORCE_SSL=false\nHOST=http://sign.example.com\nFILE_URLS_EXPIRE_MINUTES=10080\nSMTP_AUTHENTICATION=none\n", encoding="utf-8")
            cmp.write_text(
                "services:\n"
                "  docuseal:\n"
                "    image: docuseal/docuseal:3.3.0\n"
                "  postgres:\n"
                "    image: postgres:16\n"
                "    ports:\n"
                "      - '5432:5432'\n",
                encoding="utf-8",
            )
            ids = {f.rule_id for f in audit_docuseal(env, cmp)}
            self.assertTrue({"DOCU-001", "DOCU-002", "DOCU-003", "DOCU-004", "DOCU-005", "DOCU-006", "DOCU-007"}.issubset(ids))

    def test_hardened_docuseal_clean(self):
        with tempfile.TemporaryDirectory() as td:
            env = pathlib.Path(td) / ".env"
            cmp = pathlib.Path(td) / "docker-compose.yml"
            env.write_text(
                "SECRET_KEY_BASE=9aB3cD5eF7gH9iJ1kL3mN5oP7qR9sT1uV3wX5yZ7aB9cD1eF3gH5iJ7kL9mN1oP3\n"
                "FORCE_SSL=true\n"
                "HOST=sign.example.com\n"
                "FILE_URLS_EXPIRE_MINUTES=60\n",
                encoding="utf-8",
            )
            cmp.write_text(
                "services:\n"
                "  docuseal:\n"
                "    image: docuseal/docuseal:3.3.8\n",
                encoding="utf-8",
            )
            self.assertEqual(audit_docuseal(env, cmp), [])


if __name__ == "__main__":
    unittest.main()
