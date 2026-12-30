import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_ollama_config

class TestOllamaV2(unittest.TestCase):
    def test_systemd_multi_env_and_bare_port_and_wildcard_cors(self):
        cfg = 'Environment="OLLAMA_HOST=:11434" "OLLAMA_ORIGINS=https://*.evil.com" "OLLAMA_DEBUG=1"\n'
        ids = {f["id"] for f in audit_ollama_config(cfg)}
        self.assertEqual(ids, {"OL-NET-001", "OL-CORS-001", "OL-DEBUG-001"})

    def test_hardened_clean(self):
        cfg = "export OLLAMA_HOST=127.0.0.1:11434 # local only\nOLLAMA_ORIGINS=https://app.internal\n"
        self.assertEqual(len(audit_ollama_config(cfg)), 0)

if __name__ == "__main__":
    unittest.main()
