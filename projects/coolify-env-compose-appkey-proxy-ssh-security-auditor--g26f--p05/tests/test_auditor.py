import pathlib
import tempfile
import unittest
from src.auditor import audit_coolify
from src.engine import to_sarif


class TestCoolifyAuditor(unittest.TestCase):
    def test_detects_vulnerable_coolify_stack(self):
        with tempfile.TemporaryDirectory() as td:
            env = pathlib.Path(td) / ".env"
            cmp = pathlib.Path(td) / "docker-compose.yml"
            env.write_text("APP_KEY=changeme\nAPP_DEBUG=true\nDB_PASSWORD=123456\n", encoding="utf-8")
            cmp.write_text(
                "services:\n"
                "  coolify:\n"
                "    image: ghcr.io/coollabsio/coolify:4.0.0-beta.400\n"
                "    privileged: true\n"
                "    volumes:\n"
                "      - /var/run/docker.sock:/var/run/docker.sock\n"
                "  postgres:\n"
                "    image: postgres:16\n"
                "    ports:\n"
                "      - '5432:5432'\n",
                encoding="utf-8",
            )
            findings = audit_coolify(env, cmp)
            ids = {f.rule_id for f in findings}
            self.assertTrue({"COOLIFY-001", "COOLIFY-002", "COOLIFY-003", "COOLIFY-005", "COOLIFY-006", "COOLIFY-007", "COOLIFY-008"}.issubset(ids))
            sarif = to_sarif("coolify-security-auditor", "1.0.0", findings)
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertEqual(len(sarif["runs"][0]["results"]), len(findings))

    def test_hardened_stack_passes_clean(self):
        with tempfile.TemporaryDirectory() as td:
            env = pathlib.Path(td) / ".env"
            cmp = pathlib.Path(td) / "docker-compose.yml"
            env.write_text(
                "APP_KEY=base64:K9xP2mQ7vL4nR8wT1yB6cF3hJ5dG0sA9zE2uN7kM4qW=\n"
                "APP_DEBUG=false\n"
                "DB_PASSWORD=Tr9#Lm4!Vx8@Qp2$Wn7^Zk5&Hy1*Bc6\n",
                encoding="utf-8",
            )
            cmp.write_text(
                "services:\n"
                "  coolify:\n"
                "    image: ghcr.io/coollabsio/coolify:4.0.0-beta.471\n"
                "  postgres:\n"
                "    image: postgres:16\n"
                "    ports:\n"
                "      - '127.0.0.1:5432:5432'\n",
                encoding="utf-8",
            )
            self.assertEqual(audit_coolify(env, cmp), [])


if __name__ == "__main__":
    unittest.main()
