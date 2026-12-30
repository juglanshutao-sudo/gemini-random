import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_portainer_compose

class TestPortainerV2(unittest.TestCase):
    def test_detects_bypasses_and_no_fp_on_edge(self):
        yml = """services:
  portainer:
    image: portainer/portainer-ce
    privileged: true
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
    ports:
      - "[::]:9000:9000"
      - "9443:9443"
    environment:
      - EDGE_INSECURE_POLL=0
      - OTHER_FLAG=true
"""
        ids = {f["id"] for f in audit_portainer_compose(yml)}
        self.assertIn("PORT-SOCK-001", ids)
        self.assertIn("PORT-TLS-001", ids)
        self.assertIn("PORT-PRIV-001", ids)
        self.assertNotIn("PORT-TLS-002", ids)
        self.assertNotIn("PORT-EDGE-001", ids)

if __name__ == "__main__":
    unittest.main()
