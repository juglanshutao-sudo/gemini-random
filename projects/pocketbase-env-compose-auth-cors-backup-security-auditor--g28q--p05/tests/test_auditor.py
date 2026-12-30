import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit

class TestPocketBaseAuditor(unittest.TestCase):
    def test_vulnerable_and_command_flags_and_sarif_dedup(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            with open(cpath, "w") as f:
                f.write("""services:
  pb:
    image: ghcr.io/muchobien/pocketbase:0.39.6
    command: ["/usr/local/bin/pocketbase", "serve", "--origins=*", "--dev"]
    ports: ["8090:8090"]
    volumes:
      - /:/host
      - /var/run/docker.sock:/var/run/docker.sock
    cap_add: [SYS_MODULE, BPF]
    security_opt: ["label:disable"]
    environment:
      PB_ENCRYPTION_KEY: short
      PB_S3_ENDPOINT: http://minio.internal:9000
""")
            res = audit(compose_path=cpath)
            ids = [x["rule_id"] for x in res["findings"]]
            for rid in ("PBASE-001", "PBASE-002", "PBASE-004", "PBASE-005", "PBASE-006", "PBASE-007", "PBASE-ESC4", "PBASE-ESC5", "PBASE-ESC7", "PBASE-ESC8"):
                self.assertIn(rid, ids)
            # SARIF rules deduplicated (ESC4 fired twice)
            sarif_rules = res["sarif"]["runs"][0]["tool"]["driver"]["rules"]
            rule_ids = [r["id"] for r in sarif_rules]
            self.assertEqual(len(rule_ids), len(set(rule_ids)))
            self.assertIn("security-severity", sarif_rules[0]["properties"])

    def test_forged_digest_and_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "docker-compose.yml")
            with open(cpath, "w") as f:
                f.write("""services:
  pb:
    image: ghcr.io/muchobien/pocketbase:edge@sha256:short
    ports: ["127.0.0.1:8090:8090"]
    environment: [PB_ENCRYPTION_KEY: "x9!K2mQ7#vL4pR8@nW1zT6$bC3fH5jD0"]
""")
            res = audit(compose_path=cpath)
            ids = {x["rule_id"] for x in res["findings"]}
            self.assertIn("PBASE-001", ids)
            self.assertNotIn("PBASE-002", ids)
            self.assertNotIn("PBASE-006", ids)

if __name__ == "__main__":
    unittest.main()
