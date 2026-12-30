import pathlib
import tempfile
import unittest
from src.auditor import audit_plane


class TestPlaneAuditor(unittest.TestCase):
    def test_flags_insecure_plane_config(self):
        with tempfile.TemporaryDirectory() as td:
            env = pathlib.Path(td) / ".env"
            cmp = pathlib.Path(td) / "docker-compose.yml"
            env.write_text("SECRET_KEY=secret\nDEBUG=1\nCORS_ALLOWED_ORIGINS=*\nSSL_VERIFY=0\nTRUSTED_PROXIES=*\n", encoding="utf-8")
            cmp.write_text(
                "services:\n"
                "  api:\n"
                "    image: artifacts.plane.so/makeplane/plane-backend:v1.4.2\n"
                "  plane-db:\n"
                "    image: postgres:15\n"
                "    ports:\n"
                "      - '5432:5432'\n",
                encoding="utf-8",
            )
            ids = {f.rule_id for f in audit_plane(env, cmp)}
            self.assertTrue({"PLANE-001", "PLANE-002", "PLANE-003", "PLANE-004", "PLANE-005", "PLANE-007", "PLANE-008"}.issubset(ids))

    def test_hardened_plane_clean(self):
        with tempfile.TemporaryDirectory() as td:
            env = pathlib.Path(td) / ".env"
            cmp = pathlib.Path(td) / "docker-compose.yml"
            env.write_text(
                "SECRET_KEY=9aB3cD5eF7gH9iJ1kL3mN5oP7qR9sT1uV3wX5yZ7aB9cD1eF3gH\n"
                "DEBUG=0\n"
                "CORS_ALLOWED_ORIGINS=https://plane.example.org\n"
                "SSL_VERIFY=1\n"
                "TRUSTED_PROXIES=10.0.0.1\n",
                encoding="utf-8",
            )
            cmp.write_text(
                "services:\n"
                "  api:\n"
                "    image: artifacts.plane.so/makeplane/plane-backend:v1.5.2\n",
                encoding="utf-8",
            )
            self.assertEqual(audit_plane(env, cmp), [])


if __name__ == "__main__":
    unittest.main()
