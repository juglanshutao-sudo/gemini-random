import pathlib, tempfile, unittest
from src.auditor import audit_coolify
from src.engine import to_sarif


class TestCoolifyAuditorV2(unittest.TestCase):
    def test_detects_vulnerable_stack_and_container_escapes(self):
        with tempfile.TemporaryDirectory() as td:
            env = pathlib.Path(td) / "prod.env"
            cmp = pathlib.Path(td) / "docker-compose.yml"
            env.write_text("APP_KEY=changeme\nAPP_DEBUG=true\nDB_PASSWORD=123456\n", encoding="utf-8")
            cmp.write_text(
                "services:\n"
                "  coolify:\n"
                "    image: ghcr.io/coollabsio/coolify:4.0.0-beta.400\n"
                "    env_file: prod.env\n"
                "    privileged: 'true'\n"
                "    network_mode: host\n"
                "    cap_add: [SYS_ADMIN]\n"
                "    volumes:\n"
                "      - /var/run/docker.sock:/var/run/docker.sock:ro\n"
                "  postgres:\n"
                "    image: postgres:16\n"
                "    ports:\n"
                "      - '[::]:5432:5432'\n",
                encoding="utf-8",
            )
            ids = {f.rule_id for f in audit_coolify(None, cmp)}
            self.assertTrue({"COOLIFY-001", "COOLIFY-002", "COOLIFY-003", "COOLIFY-005", "COOLIFY-008",
                             "COOLIFY-ESC-01", "COOLIFY-ESC-02", "COOLIFY-ESC-03", "COOLIFY-ESC-04"}.issubset(ids))
            self.assertEqual(to_sarif("coolify", "2.0.0", audit_coolify(None, cmp))["version"], "2.1.0")

    def test_hardened_ipv6_loopback_passes_clean(self):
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
                "      - '[::1]:5432:5432'\n",
                encoding="utf-8",
            )
            self.assertEqual(audit_coolify(env, cmp), [])


if __name__ == "__main__":
    unittest.main()
