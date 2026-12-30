import tempfile, unittest
from pathlib import Path
from src.auditor import audit_file, to_sarif

VULN_COMPOSE = """
services:
  rocketchat:
    image: registry.rocket.chat/rocketchat/rocket.chat:latest
    environment:
      - MONGO_URL=mongodb://mongo:27017/rocketchat?replicaSet=rs0
      - ROOT_URL=http://chat.corp.example
      - OVERWRITE_SETTING_API_CORS_Origin=*
      - OVERWRITE_SETTING_Accounts_TwoFactorAuthentication_Enabled=false
      - OVERWRITE_SETTING_API_Enable_Rate_Limiter=false
      - ADMIN_PASS=changeme
      - NODE_TLS_REJECT_UNAUTHORIZED=0
  mongo:
    ports:
      - "0.0.0.0:27017:27017"
"""

SAFE_COMPOSE = """
services:
  rocketchat:
    image: registry.rocket.chat/rocketchat/rocket.chat:8.0.1
    environment:
      - MONGO_URL=mongodb://rc_user:S3curePass!99@mongo:27017/rocketchat?replicaSet=rs0&authSource=admin&tls=true
      - ROOT_URL=https://chat.corp.example
      - OVERWRITE_SETTING_API_CORS_Origin=https://chat.corp.example
      - OVERWRITE_SETTING_Accounts_TwoFactorAuthentication_Enabled=true
      - OVERWRITE_SETTING_API_Enable_Rate_Limiter=true
"""


class TestRocketChatAuditor(unittest.TestCase):
    def test_detects_vulnerable_compose(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "docker-compose.yml"
            p.write_text(VULN_COMPOSE, encoding="utf-8")
            findings = audit_file(p)
            ids = {f.rule_id for f in findings}
            for expected in ("RC-001", "RC-003", "RC-004", "RC-005", "RC-006", "RC-007", "RC-008", "RC-009", "RC-010"):
                self.assertIn(expected, ids)
            sarif = to_sarif("rocketchat-security-auditor", "1.0.0", "https://docs.rocket.chat", findings)
            self.assertEqual(sarif["version"], "2.1.0")

    def test_hardened_compose_passes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "docker-compose.yml"
            p.write_text(SAFE_COMPOSE, encoding="utf-8")
            self.assertEqual(audit_file(p), [])


if __name__ == "__main__":
    unittest.main()
