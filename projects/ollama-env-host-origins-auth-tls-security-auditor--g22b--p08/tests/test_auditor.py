import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_ollama_config

class TestOllamaAuditor(unittest.TestCase):
    def test_detects_public_bind_and_wildcard_origins(self):
        cfg = """OLLAMA_HOST=0.0.0.0:11434
OLLAMA_ORIGINS=*
OLLAMA_DEBUG=1
"""
        findings = audit_ollama_config(cfg)
        ids = {x["id"] for x in findings}
        self.assertIn("OL-NET-001", ids)
        self.assertIn("OL-CORS-001", ids)
        self.assertIn("OL-DEBUG-001", ids)

    def test_hardened_ollama_env(self):
        cfg = """OLLAMA_HOST=127.0.0.1:11434
OLLAMA_ORIGINS=https://app.internal.example
OLLAMA_DEBUG=0
"""
        findings = audit_ollama_config(cfg)
        self.assertEqual(len(findings), 0)

if __name__ == "__main__":
    unittest.main()
