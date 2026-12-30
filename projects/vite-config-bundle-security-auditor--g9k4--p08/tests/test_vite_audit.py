import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from vite_audit import audit_vite_config


def test_insecure_vite_config():
    cfg = """
import { defineConfig, loadEnv } from 'vite'
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  return {
    envPrefix: '',
    define: { 'process.env': env },
    server: {
      host: '0.0.0.0',
      allowedHosts: true,
      cors: true,
      fs: { strict: false }
    },
    build: { sourcemap: true }
  }
})
"""
    ids = {f.rule_id for f in audit_vite_config(cfg)}
    for exp in ["VIT001", "VIT002", "VIT003", "VIT004", "VIT005", "VIT006", "VIT007"]:
        assert exp in ids, f"Missing {exp} in {ids}"


def test_hardened_and_comment_ignored():
    cfg = """
// server: { host: true, cors: true, allowedHosts: true }
export default {
  server: {
    host: '127.0.0.1',
    fs: { strict: true }
  },
  build: { sourcemap: 'hidden' }
}
"""
    assert audit_vite_config(cfg) == []
