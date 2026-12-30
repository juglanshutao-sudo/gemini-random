import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_n8n_config


class TestN8nAuditor(unittest.TestCase):
    def test_inline_comments_quotes_and_dangerous_modules(self):
        env = """
N8N_PROTOCOL=http # plaintext
WEBHOOK_URL="  http://n8n.example.com/"
N8N_SECURE_COOKIE=no # local
NODE_FUNCTION_ALLOW_EXTERNAL=child_process,fs
N8N_ENCRYPTION_KEY=short # padded comment to beat naive len check
N8N_HOST=0.0.0.0
"""
        ids = {f["id"] for f in audit_n8n_config(env)}
        self.assertTrue({"N8N-TLS-001", "N8N-TLS-002", "N8N-COOKIE-001", "N8N-SANDBOX-001", "N8N-CRYPTO-001", "N8N-NET-001"} <= ids)
        with self.assertRaises(json.JSONDecodeError):
            audit_n8n_config("{bad json")


if __name__ == "__main__":
    unittest.main()
