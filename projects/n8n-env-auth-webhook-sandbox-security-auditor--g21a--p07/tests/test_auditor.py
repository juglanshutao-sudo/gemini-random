import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_n8n_config


class TestN8nAuditor(unittest.TestCase):
    def test_bad_and_good(self):
        bad = """
N8N_SECURE_COOKIE=false
N8N_PROTOCOL=http
WEBHOOK_URL=http://n8n.example.com/
NODE_FUNCTION_ALLOW_EXTERNAL=*
N8N_BLOCK_ENV_ACCESS_IN_NODE=false
N8N_ENCRYPTION_KEY=shortkey
"""
        ids = {f["rule_id"] for f in audit_n8n_config(bad)}
        self.assertTrue({"N8N-AUTH-001", "N8N-TLS-001", "N8N-TLS-002", "N8N-EXEC-001", "N8N-CRED-001", "N8N-CRED-002"}.issubset(ids))
        good = """
N8N_SECURE_COOKIE=true
N8N_PROTOCOL=https
WEBHOOK_URL=https://n8n.example.com/
NODE_FUNCTION_ALLOW_EXTERNAL=lodash
N8N_BLOCK_ENV_ACCESS_IN_NODE=true
N8N_ENCRYPTION_KEY=aVeryStrongRandomEncryptionKey32Chars
"""
        self.assertEqual(audit_n8n_config(good), [])


if __name__ == "__main__":
    unittest.main()
