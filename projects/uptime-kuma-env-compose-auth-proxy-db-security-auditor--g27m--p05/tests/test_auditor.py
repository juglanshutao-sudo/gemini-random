import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
import auditor

class TestUptimeKumaAuditor(unittest.TestCase):
    def test_vulnerable_and_escape(self):
        with tempfile.TemporaryDirectory() as d:
            envp = os.path.join(d, ".env")
            compp = os.path.join(d, "docker-compose.yml")
            open(envp, "w").write("UPTIME_KUMA_TRUST_PROXY=0.0.0.0/0 # inline comment\nUPTIME_KUMA_DB_TYPE=mariadb\nUPTIME_KUMA_DB_PASSWORD=changeme\n")
            open(compp, "w").write("""services:
  db:
    image: mariadb:11
    network_mode: host
  kuma:
    image: louislam/uptime-kuma:2.1.0-dev
    ports: ["3001:3001"]
    cap_add: [CAP_SYS_ADMIN]
    volumes:
      - /run/podman/podman.sock:/var/run/docker.sock:ro
    security_opt:
      - seccomp:unconfined
    ipc: host
""")
            res = auditor.audit(envp, compp)
            ids = {f["rule_id"] for f in res["findings"]}
            for req in ("UKUMA-001", "UKUMA-003", "UKUMA-004", "UKUMA-005", "UKUMA-ESC2", "UKUMA-ESC4", "UKUMA-ESC5", "UKUMA-ESC6", "UKUMA-ESC7"):
                self.assertIn(req, ids)

    def test_hardened_and_digest_and_precedence(self):
        with tempfile.TemporaryDirectory() as d:
            envp = os.path.join(d, ".env")
            compp = os.path.join(d, "docker-compose.yml")
            open(envp, "w").write("UPTIME_KUMA_TRUST_PROXY=true\n")
            open(compp, "w").write("""services:
  kuma:
    image: louislam/uptime-kuma@sha256:abcdef1234567890
    ports:
      - "127.0.0.1:3001:3001"
      - "0.0.0.0:3001:8080"
    environment:
      UPTIME_KUMA_TRUST_PROXY: "127.0.0.1" # compose overrides .env
""")
            res = auditor.audit(envp, compp)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
