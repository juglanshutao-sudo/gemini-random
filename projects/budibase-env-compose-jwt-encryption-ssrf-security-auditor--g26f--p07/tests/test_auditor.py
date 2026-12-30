import pathlib, tempfile, unittest
from src.auditor import audit_budibase


class TestBudibaseAuditorV2(unittest.TestCase):
    def test_flags_rc_prerelease_incomplete_blacklist_and_latest(self):
        with tempfile.TemporaryDirectory() as td:
            env = pathlib.Path(td) / ".env"
            cmp = pathlib.Path(td) / "docker-compose.yml"
            env.write_text("JWT_SECRET=test\nINTERNAL_API_KEY=changeme\nAPI_ENCRYPTION_KEY=1234\nBLACKLIST_IPS=169.254.169.254\n", encoding="utf-8")
            cmp.write_text(
                "services:\n"
                "  app-service:\n"
                "    image: budibase/apps:3.33.4-rc.1\n"
                "  worker-service:\n"
                "    image: budibase/worker:latest\n"
                "  couchdb:\n"
                "    image: ibmcom/couchdb3\n"
                "    ports:\n"
                "      - '5984:5984'\n",
                encoding="utf-8",
            )
            ids = {f.rule_id for f in audit_budibase(env, cmp)}
            self.assertTrue({"BUDI-001", "BUDI-002", "BUDI-003", "BUDI-005", "BUDI-007", "BUDI-008", "BUDI-009"}.issubset(ids))

    def test_hardened_budibase_clean(self):
        with tempfile.TemporaryDirectory() as td:
            env = pathlib.Path(td) / ".env"
            cmp = pathlib.Path(td) / "docker-compose.yml"
            env.write_text(
                "JWT_SECRET=K9xP2mQ7vL4nR8wT1yB6cF3hJ5dG0sA9\n"
                "INTERNAL_API_KEY=M4qW8eR2tY6uI0oP3aS7dF1gH5jK9lZ2\n"
                "API_ENCRYPTION_KEY=Z9xC3vB7nM1qW5eR9tY3uI7oP1aS5dF8\n"
                "OIDC_ALLOW_UNVERIFIED_EMAIL_LINKING=false\n"
                "BLACKLIST_IPS=169.254.169.254,127.0.0.0/8,10.0.0.0/8\n",
                encoding="utf-8",
            )
            cmp.write_text("services:\n  app-service:\n    image: budibase/apps:3.33.4\n", encoding="utf-8")
            self.assertEqual(audit_budibase(env, cmp), [])


if __name__ == "__main__":
    unittest.main()
