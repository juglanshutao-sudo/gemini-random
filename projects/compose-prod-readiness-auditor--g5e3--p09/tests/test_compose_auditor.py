import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from compose_auditor import audit_compose


class TestComposeAuditorV2(unittest.TestCase):
    def test_long_syntax_fallback_secret_and_registry_port(self):
        yml = """
services:
  app:
    image: localhost:5000/myapp
    ports:
      - target: 9090
        published: 9090
        host_ip: "0.0.0.0"
    volumes:
      - type: bind
        source: /var/run/docker.sock
        target: /var/run/docker.sock
    environment:
      DB_PASSWORD: "${DB_PASSWORD:-hunter2}"
      API_KEY: null
    healthcheck:
      disable: true
"""
        findings = audit_compose(yml)
        ids = {f.rule_id for f in findings}
        for exp in ("CMP004", "CMP005", "CMP006", "CMP007", "CMP008"):
            self.assertIn(exp, ids)
        # Ensure API_KEY: null did NOT false-positive
        self.assertFalse(any("API_KEY" in f.message for f in findings))


if __name__ == "__main__":
    unittest.main()
