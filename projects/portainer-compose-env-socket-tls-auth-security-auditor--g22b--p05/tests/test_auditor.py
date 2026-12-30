import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_portainer_compose


class TestPortainerAuditor(unittest.TestCase):
    def test_detects_risky_compose(self):
        yml = """
services:
  portainer:
    image: portainer/portainer-ce:latest
    ports:
      - "9000:9000"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
    command: --no-auth
"""
        ids = {f["id"] for f in audit_portainer_compose(yml)}
        self.assertTrue({"PORT-SOCK-001", "PORT-TLS-001", "PORT-AUTH-001"} <= ids)


if __name__ == "__main__":
    unittest.main()
